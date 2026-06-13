from flask import Flask, request, jsonify, render_template, send_from_directory
from flask_cors import CORS
import mysql.connector
from config import Config
import openai
import requests
import json
from datetime import datetime, timedelta
import nltk
from nltk.tokenize import word_tokenize
from nltk.corpus import stopwords
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from models.simple_recommender import SimpleRecommender
from textblob import TextBlob
import re
import os
import jwt
import bcrypt
import uuid
from functools import wraps

# Download required NLTK data
nltk.download('punkt')
nltk.download('stopwords')

app = Flask(__name__, static_folder='static')
CORS(app, origins="*", supports_credentials=True)
app.config.from_object(Config)

# JWT Secret Key (in production, use a secure secret key)
app.config['JWT_SECRET_KEY'] = 'your-secret-key-change-in-production'
app.config['JWT_ACCESS_TOKEN_EXPIRES'] = timedelta(hours=24)

# Initialize OpenAI
openai.api_key = app.config['OPENAI_API_KEY']

# Initialize recommender
simple_recommender = SimpleRecommender()

# Database connection
def get_db_connection():
    try:
        # Print connection parameters for debugging (without password)
        print(f"Attempting to connect to MySQL with user: {app.config['MYSQL_USER']}")
        print(f"Database: {app.config['MYSQL_DATABASE']}")
        print(f"Host: {app.config['MYSQL_HOST']}")
        
        # Try connecting with explicit authentication
        connection = mysql.connector.connect(
            host=app.config['MYSQL_HOST'],
            user=app.config['MYSQL_USER'],
            password=app.config['MYSQL_PASSWORD'],
            database=app.config['MYSQL_DATABASE'],
            auth_plugin='mysql_native_password',
            use_pure=True  # Use pure Python implementation
        )
        print("Successfully connected to MySQL!")
        return connection
    except mysql.connector.Error as err:
        print(f"Error connecting to MySQL: {err}")
        if err.errno == 1045:  # Access denied error
            print("Access denied. Please check your MySQL username and password.")
            print("You can reset your MySQL root password by following these steps:")
            print("1. Stop MySQL: net stop mysql")
            print("2. Start MySQL in safe mode: mysqld --skip-grant-tables --skip-networking")
            print("3. In another terminal: mysql -u root")
            print("4. Run: FLUSH PRIVILEGES;")
            print("5. Run: ALTER USER 'root'@'localhost' IDENTIFIED BY 'nksql8899';")
            print("6. Run: FLUSH PRIVILEGES;")
            print("7. Exit MySQL and restart MySQL service")
        elif err.errno == 2003:  # Can't connect to server
            print("Could not connect to MySQL server. Is it running?")
            print("Try: net start mysql")
        raise

# JWT Token functions
def create_token(user_id: str) -> str:
    """Create JWT token for user"""
    payload = {
        'user_id': user_id,
        'exp': datetime.utcnow() + app.config['JWT_ACCESS_TOKEN_EXPIRES'],
        'iat': datetime.utcnow()
    }
    return jwt.encode(payload, app.config['JWT_SECRET_KEY'], algorithm='HS256')

def verify_token(token: str) -> dict:
    """Verify JWT token and return payload"""
    try:
        payload = jwt.decode(token, app.config['JWT_SECRET_KEY'], algorithms=['HS256'])
        return payload
    except jwt.ExpiredSignatureError:
        raise Exception('Token has expired')
    except jwt.InvalidTokenError:
        raise Exception('Invalid token')

# Authentication decorator
def token_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        token = None
        auth_header = request.headers.get('Authorization')
        
        if auth_header:
            try:
                token = auth_header.split(" ")[1]
            except IndexError:
                return jsonify({'error': 'Invalid token format'}), 401
        
        if not token:
            return jsonify({'error': 'Token is missing'}), 401
        
        try:
            payload = verify_token(token)
            current_user_id = payload['user_id']
        except Exception as e:
            return jsonify({'error': str(e)}), 401
        
        return f(current_user_id, *args, **kwargs)
    
    return decorated

# Initialize database tables
def init_db():
    conn = get_db_connection()
    cursor = conn.cursor()
    
    try:
        # Drop existing tables in correct order to avoid foreign key conflicts
        cursor.execute('DROP TABLE IF EXISTS user_reading_history')
        cursor.execute('DROP TABLE IF EXISTS user_favorites')
        cursor.execute('DROP TABLE IF EXISTS user_ratings')
        cursor.execute('DROP TABLE IF EXISTS user_preferences')
        cursor.execute('DROP TABLE IF EXISTS books')
        cursor.execute('DROP TABLE IF EXISTS users')
        
        # Create users table with additional fields
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS users (
                id VARCHAR(255) PRIMARY KEY,
                full_name VARCHAR(255) NOT NULL,
                email VARCHAR(255) UNIQUE NOT NULL,
                password_hash VARCHAR(255) NOT NULL,
                profile_picture VARCHAR(255),
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
            )
        ''')
        
        # Create books table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS books (
                id VARCHAR(255) PRIMARY KEY,
                title VARCHAR(255) NOT NULL,
                authors TEXT,
                description TEXT,
                categories TEXT,
                average_rating FLOAT,
                ratings_count INT,
                thumbnail_url VARCHAR(255),
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FULLTEXT(title, authors, description, categories)
            )
        ''')
        
        # Create user_preferences table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS user_preferences (
                user_id VARCHAR(255) PRIMARY KEY,
                genres JSON,
                favorite_authors JSON,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
            )
        ''')
        
        # Create user_ratings table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS user_ratings (
                id INT AUTO_INCREMENT PRIMARY KEY,
                user_id VARCHAR(255) NOT NULL,
                book_id VARCHAR(255) NOT NULL,
                rating INT NOT NULL CHECK (rating >= 1 AND rating <= 5),
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
                FOREIGN KEY (book_id) REFERENCES books(id) ON DELETE CASCADE,
                UNIQUE KEY unique_user_book (user_id, book_id)
            )
        ''')
        
        # Create user_reading_history table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS user_reading_history (
                id INT AUTO_INCREMENT PRIMARY KEY,
                user_id VARCHAR(255) NOT NULL,
                book_id VARCHAR(255) NOT NULL,
                viewed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
                FOREIGN KEY (book_id) REFERENCES books(id) ON DELETE CASCADE,
                UNIQUE KEY unique_user_book_view (user_id, book_id)
            )
        ''')
        
        # Create user_favorites table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS user_favorites (
                id INT AUTO_INCREMENT PRIMARY KEY,
                user_id VARCHAR(255) NOT NULL,
                book_id VARCHAR(255) NOT NULL,
                added_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
                FOREIGN KEY (book_id) REFERENCES books(id) ON DELETE CASCADE,
                UNIQUE KEY unique_user_book_favorite (user_id, book_id)
            )
        ''')
        
        # Clean up old placeholder URLs
        try:
            cursor.execute('''
                UPDATE books 
                SET thumbnail_url = REPLACE(thumbnail_url, 'via.placeholder.com', 'dummyimage.com')
                WHERE thumbnail_url LIKE '%via.placeholder.com%'
            ''')
            updated_count = cursor.rowcount
            if updated_count > 0:
                print(f"Updated {updated_count} books with old placeholder URLs")
        except Exception as e:
            print(f"Error cleaning up placeholder URLs: {e}")
        
        conn.commit()
        print("Database tables created successfully!")
        
    except Exception as e:
        print(f"Error creating database tables: {e}")
        conn.rollback()
        raise
    finally:
        cursor.close()
        conn.close()

# Authentication routes
@app.route('/api/auth/signup', methods=['POST'])
def signup():
    """User registration endpoint"""
    try:
        data = request.get_json()
        
        # Validate required fields
        required_fields = ['fullName', 'email', 'password']
        for field in required_fields:
            if not data.get(field):
                return jsonify({'error': f'{field} is required'}), 400
        
        # Validate email format
        email = data['email'].lower().strip()
        if not re.match(r'^[^@]+@[^@]+\.[^@]+$', email):
            return jsonify({'error': 'Invalid email format'}), 400
        
        # Validate password strength
        password = data['password']
        if len(password) < 6:
            return jsonify({'error': 'Password must be at least 6 characters long'}), 400
        
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        
        # Check if user already exists
        cursor.execute('SELECT id FROM users WHERE email = %s', (email,))
        if cursor.fetchone():
            cursor.close()
            conn.close()
            return jsonify({'error': 'User with this email already exists'}), 409
        
        # Create new user
        user_id = str(uuid.uuid4())
        password_hash = bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')
        
        cursor.execute('''
            INSERT INTO users (id, full_name, email, password_hash)
            VALUES (%s, %s, %s, %s)
        ''', (user_id, data['fullName'], email, password_hash))
        
        # Save user preferences if provided
        if data.get('preferences'):
            preferences = data['preferences']
            cursor.execute('''
                INSERT INTO user_preferences (user_id, genres, favorite_authors)
                VALUES (%s, %s, %s)
            ''', (
                user_id,
                json.dumps(preferences.get('genres', [])),
                json.dumps(preferences.get('favoriteAuthors', []))
            ))
        
        conn.commit()
        
        # Get user data for response
        cursor.execute('''
            SELECT u.id, u.full_name, u.email, u.profile_picture,
                   up.genres, up.favorite_authors
            FROM users u
            LEFT JOIN user_preferences up ON u.id = up.user_id
            WHERE u.id = %s
        ''', (user_id,))
        
        user_data = cursor.fetchone()
        cursor.close()
        conn.close()
        
        # Prepare user object for response
        user = {
            'id': user_data['id'],
            'fullName': user_data['full_name'],
            'email': user_data['email'],
            'profilePicture': user_data['profile_picture'],
            'preferences': {
                'genres': json.loads(user_data['genres']) if user_data['genres'] else [],
                'favoriteAuthors': json.loads(user_data['favorite_authors']) if user_data['favorite_authors'] else []
            }
        }
        
        # Create JWT token
        token = create_token(user_id)
        
        return jsonify({
            'user': user,
            'token': token,
            'message': 'User registered successfully'
        }), 201
        
    except Exception as e:
        print(f"Signup error: {str(e)}")
        return jsonify({'error': 'Registration failed'}), 500

@app.route('/api/auth/login', methods=['POST'])
def login():
    """User login endpoint"""
    try:
        data = request.get_json()
        
        # Validate required fields
        if not data.get('email') or not data.get('password'):
            return jsonify({'error': 'Email and password are required'}), 400
        
        email = data['email'].lower().strip()
        password = data['password']
        
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        
        # Get user by email
        cursor.execute('''
            SELECT u.id, u.full_name, u.email, u.password_hash, u.profile_picture,
                   up.genres, up.favorite_authors
            FROM users u
            LEFT JOIN user_preferences up ON u.id = up.user_id
            WHERE u.email = %s
        ''', (email,))
        
        user_data = cursor.fetchone()
        cursor.close()
        conn.close()
        
        if not user_data:
            return jsonify({'error': 'Invalid email or password'}), 401
        
        # Verify password
        if not bcrypt.checkpw(password.encode('utf-8'), user_data['password_hash'].encode('utf-8')):
            return jsonify({'error': 'Invalid email or password'}), 401
        
        # Prepare user object for response
        user = {
            'id': user_data['id'],
            'fullName': user_data['full_name'],
            'email': user_data['email'],
            'profilePicture': user_data['profile_picture'],
            'preferences': {
                'genres': json.loads(user_data['genres']) if user_data['genres'] else [],
                'favoriteAuthors': json.loads(user_data['favorite_authors']) if user_data['favorite_authors'] else []
            }
        }
        
        # Create JWT token
        token = create_token(user_data['id'])
        
        return jsonify({
            'user': user,
            'token': token,
            'message': 'Login successful'
        })
        
    except Exception as e:
        print(f"Login error: {str(e)}")
        return jsonify({'error': 'Login failed'}), 500

@app.route('/api/auth/google', methods=['POST'])
def google_login():
    """Google OAuth login endpoint (simplified for demo)"""
    try:
        # In a real implementation, you would verify the Google token here
        # For demo purposes, we'll create a mock Google user
        
        # Generate a mock Google user
        user_id = str(uuid.uuid4())
        email = f"google_user_{user_id[:8]}@gmail.com"
        full_name = "Google User"
        
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        
        # Check if user exists
        cursor.execute('SELECT id FROM users WHERE email = %s', (email,))
        existing_user = cursor.fetchone()
        
        if existing_user:
            user_id = existing_user['id']
        else:
            # Create new user for Google login
            password_hash = bcrypt.hashpw(str(uuid.uuid4()).encode('utf-8'), bcrypt.gensalt()).decode('utf-8')
            cursor.execute('''
                INSERT INTO users (id, full_name, email, password_hash)
                VALUES (%s, %s, %s, %s)
            ''', (user_id, full_name, email, password_hash))
            conn.commit()
        
        # Get user data
        cursor.execute('''
            SELECT u.id, u.full_name, u.email, u.profile_picture,
                   up.genres, up.favorite_authors
            FROM users u
            LEFT JOIN user_preferences up ON u.id = up.user_id
            WHERE u.id = %s
        ''', (user_id,))
        
        user_data = cursor.fetchone()
        cursor.close()
        conn.close()
        
        user = {
            'id': user_data['id'],
            'fullName': user_data['full_name'],
            'email': user_data['email'],
            'profilePicture': user_data['profile_picture'],
            'preferences': {
                'genres': json.loads(user_data['genres']) if user_data['genres'] else [],
                'favoriteAuthors': json.loads(user_data['favorite_authors']) if user_data['favorite_authors'] else []
            }
        }
        
        token = create_token(user_id)
        
        return jsonify({
            'user': user,
            'token': token,
            'message': 'Google login successful'
        })
        
    except Exception as e:
        print(f"Google login error: {str(e)}")
        return jsonify({'error': 'Google login failed'}), 500

@app.route('/api/auth/logout', methods=['POST'])
@token_required
def logout(current_user_id):
    """User logout endpoint"""
    # In a real implementation, you might want to blacklist the token
    # For now, we'll just return success since JWT tokens are stateless
    return jsonify({'message': 'Logout successful'})

@app.route('/api/auth/verify', methods=['GET'])
@token_required
def verify_token_endpoint(current_user_id):
    """Verify JWT token and return user data"""
    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        
        cursor.execute('''
            SELECT u.id, u.full_name, u.email, u.profile_picture,
                   up.genres, up.favorite_authors
            FROM users u
            LEFT JOIN user_preferences up ON u.id = up.user_id
            WHERE u.id = %s
        ''', (current_user_id,))
        
        user_data = cursor.fetchone()
        cursor.close()
        conn.close()
        
        if not user_data:
            return jsonify({'error': 'User not found'}), 404
        
        user = {
            'id': user_data['id'],
            'fullName': user_data['full_name'],
            'email': user_data['email'],
            'profilePicture': user_data['profile_picture'],
            'preferences': {
                'genres': json.loads(user_data['genres']) if user_data['genres'] else [],
                'favoriteAuthors': json.loads(user_data['favorite_authors']) if user_data['favorite_authors'] else []
            }
        }
        
        return jsonify(user)
        
    except Exception as e:
        print(f"Token verification error: {str(e)}")
        return jsonify({'error': 'Token verification failed'}), 500

@app.route('/api/auth/profile', methods=['PUT'])
@token_required
def update_profile(current_user_id):
    """Update user profile endpoint"""
    try:
        data = request.get_json()
        
        conn = get_db_connection()
        cursor = conn.cursor()
        
        # Update user basic info
        if data.get('fullName'):
            cursor.execute('''
                UPDATE users SET full_name = %s WHERE id = %s
            ''', (data['fullName'], current_user_id))
        
        # Update preferences
        if data.get('preferences'):
            preferences = data['preferences']
            cursor.execute('''
                INSERT INTO user_preferences (user_id, genres, favorite_authors)
                VALUES (%s, %s, %s)
                ON DUPLICATE KEY UPDATE
                genres = VALUES(genres),
                favorite_authors = VALUES(favorite_authors)
            ''', (
                current_user_id,
                json.dumps(preferences.get('genres', [])),
                json.dumps(preferences.get('favoriteAuthors', []))
            ))
        
        conn.commit()
        cursor.close()
        conn.close()
        
        # Return updated user data
        return verify_token_endpoint(current_user_id)
        
    except Exception as e:
        print(f"Profile update error: {str(e)}")
        return jsonify({'error': 'Profile update failed'}), 500

# Add this function to create a user if they don't exist
def ensure_user_exists(user_id):
    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute('''
            INSERT IGNORE INTO users (id, full_name, email, password_hash)
            VALUES (%s, %s, %s, %s)
        ''', (user_id, f"user_{user_id}", f"{user_id}@example.com", "dummy_hash"))
        conn.commit()
        
        # For demo purposes, create some sample preferences for demo_user_123
        if user_id == 'demo_user_123':
            demo_preferences = """
            I love science fiction and fantasy books, especially those with space exploration, 
            time travel, and magical worlds. I enjoy authors like Isaac Asimov, Frank Herbert, 
            J.R.R. Tolkien, and Neil Gaiman. I prefer books with complex characters, 
            philosophical themes, and epic storytelling. I also like mystery and thriller 
            novels with psychological elements.
            """
            cursor.execute('''
                INSERT INTO user_preferences (user_id, genres, favorite_authors)
                VALUES (%s, %s, %s)
                ON DUPLICATE KEY UPDATE genres = %s, favorite_authors = %s
            ''', (
                user_id, 
                json.dumps(['Science Fiction', 'Fantasy', 'Mystery', 'Thriller']),
                json.dumps(['Isaac Asimov', 'Frank Herbert', 'J.R.R. Tolkien', 'Neil Gaiman']),
                json.dumps(['Science Fiction', 'Fantasy', 'Mystery', 'Thriller']),
                json.dumps(['Isaac Asimov', 'Frank Herbert', 'J.R.R. Tolkien', 'Neil Gaiman'])
            ))
            conn.commit()
            print(f"Created demo preferences for user {user_id}")
            
    finally:
        cursor.close()
        conn.close()

# Initialize database on startup
init_db()

def cleanup_placeholder_urls():
    """Clean up any remaining via.placeholder.com URLs in the database"""
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        # Find books with old placeholder URLs
        cursor.execute('''
            SELECT id, title, thumbnail_url 
            FROM books 
            WHERE thumbnail_url LIKE '%via.placeholder.com%'
        ''')
        old_urls = cursor.fetchall()
        
        if old_urls:
            print(f"Found {len(old_urls)} books with old placeholder URLs, updating...")
            for book_id, title, old_url in old_urls:
                title_encoded = title.replace(' ', '+')
                new_url = f"https://dummyimage.com/300x400/4B0082/ffffff&text={title_encoded}"
                cursor.execute('''
                    UPDATE books 
                    SET thumbnail_url = %s 
                    WHERE id = %s
                ''', (new_url, book_id))
                print(f"Updated book '{title}' URL: {old_url} -> {new_url}")
            
            conn.commit()
            print(f"Successfully updated {len(old_urls)} books")
        else:
            print("No books with old placeholder URLs found")
            
        cursor.close()
        conn.close()
    except Exception as e:
        print(f"Error cleaning up placeholder URLs: {e}")

# Clean up any old placeholder URLs
cleanup_placeholder_urls()

# Google Books API functions
def search_google_books(query, max_results=20):
    """Search Google Books API with error handling"""
    try:
        base_url = "https://www.googleapis.com/books/v1/volumes"
        params = {
            'q': query,
            'key': app.config['GOOGLE_BOOKS_API_KEY'],
            'maxResults': max_results,
            'orderBy': 'relevance',  # Get most relevant results first
            'printType': 'books',    # Only get books, not magazines
            'fields': 'items(id,volumeInfo(title,authors,description,categories,averageRating,ratingsCount,imageLinks,publishedDate,publisher,pageCount,language))'  # Get all relevant fields
        }
        print(f"Making request to Google Books API with params: {params}")
        print(f"API Key (first 10 chars): {app.config['GOOGLE_BOOKS_API_KEY'][:10]}...")
        
        response = requests.get(base_url, params=params, timeout=10)
        print(f"Response status code: {response.status_code}")
        
        if response.status_code != 200:
            print(f"Error response: {response.text}")
            raise requests.exceptions.RequestException(f"HTTP {response.status_code}: {response.text}")
        
        # Print response headers for debugging
        print(f"Response headers: {dict(response.headers)}")
        
        data = response.json()
        
        # Print response data structure
        print(f"Response contains 'items': {'items' in data}")
        if 'items' in data:
            print(f"Number of items: {len(data['items'])}")
        if 'error' in data:
            print(f"API Error: {data['error']}")
            
        return data
    except requests.exceptions.Timeout:
        print("Google Books API request timed out")
        raise
    except requests.exceptions.RequestException as e:
        print(f"Error making request to Google Books API: {str(e)}")
        if hasattr(e, 'response') and e.response is not None:
            print(f"Error response: {e.response.text}")
        raise
    except ValueError as e:
        print(f"Error parsing Google Books API response: {str(e)}")
        raise

def get_book_cover_from_openlibrary(title, author=None):
    """Try to get book cover from OpenLibrary API"""
    try:
        # Create search query
        search_query = title
        if author:
            search_query += f" {author}"
        
        # Search OpenLibrary API
        search_url = "https://openlibrary.org/search.json"
        params = {
            'q': search_query,
            'limit': 1,
            'fields': 'key,title,author_name,cover_i'
        }
        
        response = requests.get(search_url, params=params, timeout=5)
        if response.status_code == 200:
            data = response.json()
            if data.get('docs') and len(data['docs']) > 0:
                book = data['docs'][0]
                cover_id = book.get('cover_i')
                if cover_id:
                    # OpenLibrary cover URL format
                    cover_url = f"https://covers.openlibrary.org/b/id/{cover_id}-L.jpg"
                    print(f"Found OpenLibrary cover for '{title}': {cover_url}")
                    return cover_url
        
        print(f"No OpenLibrary cover found for '{title}'")
        return None
        
    except Exception as e:
        print(f"Error getting OpenLibrary cover for '{title}': {e}")
        return None

def generate_fallback_rating(book_data):
    """Generate a reasonable fallback rating based on book popularity and metadata"""
    try:
        volume_info = book_data.get('volumeInfo', {})
        
        # Base rating factors
        base_rating = 3.5  # Default middle rating
        
        # Adjust based on page count (longer books often get better ratings)
        page_count = volume_info.get('pageCount', 0)
        if page_count and page_count > 200:
            base_rating += 0.2
        elif page_count and page_count < 100:
            base_rating -= 0.2
            
        # Adjust based on publisher (some publishers have better quality)
        publisher = volume_info.get('publisher', '').lower()
        if any(pub in publisher for pub in ['penguin', 'harper', 'simon', 'random house', 'macmillan']):
            base_rating += 0.3
            
        # Adjust based on language (English books often have more ratings)
        language = volume_info.get('language', '').lower()
        if language == 'en':
            base_rating += 0.1
            
        # Adjust based on publication date (newer books might have fewer ratings)
        published_date = volume_info.get('publishedDate', '')
        if published_date:
            try:
                year = int(published_date[:4])
                current_year = 2024
                if current_year - year < 5:  # Recent books
                    base_rating += 0.1
                elif current_year - year > 20:  # Classics
                    base_rating += 0.2
            except:
                pass
                
        # Ensure rating is within bounds
        return max(3.0, min(4.5, base_rating))
        
    except Exception as e:
        print(f"Error generating fallback rating: {str(e)}")
        return 3.5  # Safe default

def process_book_data(book_data):
    """Process book data with validation"""
    try:
        volume_info = book_data.get('volumeInfo', {})
        if not volume_info:
            raise ValueError("No volume info in book data")
            
        # Extract and validate required fields
        book_id = book_data.get('id')
        if not book_id:
            raise ValueError("No book ID found")
            
        title = volume_info.get('title')
        if not title:
            raise ValueError("No title found")
            
        authors = volume_info.get('authors', [])
        if not authors:
            authors = ['Unknown Author']  # Provide default author instead of failing
            
        description = volume_info.get('description')
        if not description:
            description = 'No description available'  # Provide default description
        
        # Better rating processing
        average_rating = volume_info.get('averageRating')
        ratings_count = volume_info.get('ratingsCount')
        
        # Convert ratings to proper format
        if average_rating is not None:
            try:
                average_rating = float(average_rating)
                # Ensure rating is between 0 and 5
                average_rating = max(0.0, min(5.0, average_rating))
            except (ValueError, TypeError):
                average_rating = 0.0
        else:
            average_rating = 0.0
            
        if ratings_count is not None:
            try:
                ratings_count = int(ratings_count)
                ratings_count = max(0, ratings_count)
            except (ValueError, TypeError):
                ratings_count = 0
        else:
            ratings_count = 0
            
        # If we have no rating or zero rating, generate a fallback
        if average_rating == 0.0:
            fallback_rating = generate_fallback_rating(book_data)
            average_rating = fallback_rating
            # Set a reasonable review count for fallback ratings
            if ratings_count == 0:
                ratings_count = 25  # Reasonable default for estimated ratings
            print(f"Using fallback rating {fallback_rating} for book: {title}")
        # If we have a rating but no count, estimate the count
        elif average_rating > 0 and ratings_count == 0:
            ratings_count = 10  # Default minimum count for books with ratings
        
        # Enhanced thumbnail URL handling - try multiple sources for better quality
        image_links = volume_info.get('imageLinks', {})
        thumbnail_url = None
        
        # Try different image sizes in order of preference (highest quality first)
        image_sizes = ['extraLarge', 'large', 'medium', 'small', 'thumbnail']
        for size in image_sizes:
            if image_links.get(size):
                thumbnail_url = image_links[size]
                break
        
        if thumbnail_url:
            # Convert HTTP to HTTPS to avoid mixed content issues
            if thumbnail_url.startswith('http://'):
                thumbnail_url = thumbnail_url.replace('http://', 'https://')
            
            # Remove any zoom parameters and ensure we get a good size
            if '&zoom=' in thumbnail_url:
                thumbnail_url = thumbnail_url.split('&zoom=')[0]
            
            # Add zoom=1 to get full resolution
            if '?' in thumbnail_url:
                thumbnail_url += '&zoom=1'
            else:
                thumbnail_url += '?zoom=1'
            
            # Convert any via.placeholder.com URLs to dummyimage.com
            if 'via.placeholder.com' in thumbnail_url:
                title_encoded = title.replace(' ', '+')
                thumbnail_url = f"https://dummyimage.com/300x400/4B0082/ffffff&text={title_encoded}"
            
            print(f"Book '{title}' has thumbnail URL: {thumbnail_url}")
        else:
            print(f"Book '{title}' has no thumbnail URL")
            # Try to get a better cover from OpenLibrary API
            try:
                author_name = authors[0] if authors else None
                openlibrary_cover = get_book_cover_from_openlibrary(title, author_name)
                if openlibrary_cover:
                    thumbnail_url = openlibrary_cover
                    print(f"Using OpenLibrary cover for '{title}': {thumbnail_url}")
                else:
                    # Fallback to dummy image
                    title_encoded = title.replace(' ', '+')
                    thumbnail_url = f"https://dummyimage.com/300x400/4B0082/ffffff&text={title_encoded}"
                    print(f"Using fallback thumbnail for '{title}': {thumbnail_url}")
            except Exception as e:
                print(f"Error getting cover for '{title}': {e}")
                title_encoded = title.replace(' ', '+')
                thumbnail_url = f"https://dummyimage.com/300x400/4B0082/ffffff&text={title_encoded}"
        
        # Extract useful links and access info
        access_info = book_data.get('accessInfo', {}) or {}
        sale_info = book_data.get('saleInfo', {}) or {}
        preview_link = volume_info.get('previewLink')
        info_link = volume_info.get('infoLink')
        canonical_link = volume_info.get('canonicalVolumeLink')
        web_reader_link = access_info.get('webReaderLink')
        epub_info = access_info.get('epub') or {}
        pdf_info = access_info.get('pdf') or {}
        buy_link = sale_info.get('buyLink')

        return {
            'id': book_id,
            'title': title,
            'authors': ', '.join(authors),
            'description': description,
            'categories': ', '.join(volume_info.get('categories', [])),
            'average_rating': average_rating,
            'ratings_count': ratings_count,
            'thumbnail_url': thumbnail_url,
            # Links and availability
            'preview_link': preview_link,
            'info_link': info_link,
            'canonical_link': canonical_link,
            'web_reader_link': web_reader_link,
            'buy_link': buy_link,
            'epub_available': bool(epub_info.get('isAvailable')),
            'pdf_available': bool(pdf_info.get('isAvailable')),
            'epub_link': epub_info.get('acsTokenLink') or epub_info.get('downloadLink'),
            'pdf_link': pdf_info.get('acsTokenLink') or pdf_info.get('downloadLink'),
        }
    except Exception as e:
        print(f"Error processing book data: {str(e)}")
        print(f"Raw book data: {book_data}")
        raise

# OpenAI recommendation functions
def get_ai_recommendations(user_preferences, reading_history):
    prompt = f"""
    Based on the following user preferences and reading history, recommend books:
    
    User Preferences: {user_preferences}
    Reading History: {reading_history}
    
    Please provide book recommendations in the following format:
    - Title
    - Author
    - Brief reason for recommendation
    """
    
    response = openai.ChatCompletion.create(
        model="gpt-3.5-turbo",
        messages=[
            {"role": "system", "content": "You are a knowledgeable book recommendation assistant."},
            {"role": "user", "content": prompt}
        ]
    )
    
    return response.choices[0].message.content

# Serve static files
@app.route('/static/<path:path>')
def serve_static(path):
    return send_from_directory('static', path)

# Routes
@app.route('/')
def home():
    return render_template('index.html')

@app.route('/search')
def search_page():
    query = request.args.get('q', '')
    return render_template('search.html', query=query)

@app.route('/api/search', methods=['GET'])
def search_books():
    query = request.args.get('q', '')
    user_id = request.args.get('user_id', '')  # Get user_id from query params
    print(f"\n=== Search Request ===")
    print(f"Raw query: {query}")
    print(f"User ID: {user_id}")
    
    if not query:
        print("Search error: Empty query received")
        return jsonify({'error': 'Query parameter is required'}), 400
    
    try:
        # Get user preferences if user_id is provided
        user_preferences = None
        if user_id:
            ensure_user_exists(user_id)  # Ensure user exists in database
            user_preferences = get_user_preferences(user_id)
            print(f"User preferences found: {bool(user_preferences)}")
        
        # Search Google Books API
        try:
            print(f"Making request to Google Books API with query: {query}")
            google_results = search_google_books(query)
            print(f"Google Books API response received. Status: {'items' in google_results}")
            
            if 'error' in google_results:
                print(f"Google Books API error: {google_results['error']}")
                return jsonify({'error': 'Failed to fetch books from Google Books API'}), 500
                
            if 'items' not in google_results:
                print("No books found in Google Books API response")
                print(f"Google Books API response: {google_results}")
                return jsonify({'error': 'No books found matching your search'}), 404
                
            print(f"Found {len(google_results['items'])} books from Google Books API")
            
        except requests.exceptions.RequestException as e:
            print(f"Network error during Google Books API request: {str(e)}")
            return jsonify({'error': 'Failed to connect to Google Books API'}), 500
        except Exception as e:
            print(f"Error in Google Books API request: {str(e)}")
            return jsonify({'error': 'Failed to fetch books from Google Books API'}), 500
            
        books = []
        
        for book_data in google_results['items']:
            try:
                book = process_book_data(book_data)
                print(f"Processing book: {book['title']}")
                
                # Calculate user matching percentage
                matching_percentage = calculate_user_matching_percentage(book, query, user_preferences)
                book['user_matching_percentage'] = matching_percentage
                print(f"User matching percentage for '{book['title']}': {matching_percentage}%")
                
                # Store in database
                try:
                    conn = get_db_connection()
                    cursor = conn.cursor()
                    cursor.execute('''
                        INSERT IGNORE INTO books 
                        (id, title, authors, description, categories, 
                         average_rating, ratings_count, thumbnail_url)
                        VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                    ''', (
                        book['id'],
                        book['title'],
                        book['authors'],
                        book['description'],
                        book['categories'],
                        book['average_rating'],
                        book['ratings_count'],
                        book['thumbnail_url']
                    ))
                    conn.commit()
                    print(f"Successfully stored book: {book['title']}")
                except mysql.connector.Error as err:
                    print(f"Database error storing book {book['id']}: {err}")
                finally:
                    cursor.close()
                    conn.close()
                
                books.append(book)
                print(f"Added book: {book['title']}")
                
            except Exception as e:
                print(f"Error processing book: {str(e)}")
                continue
        
        if not books:
            print("No valid books found after processing")
            return jsonify({'error': 'No books found matching your search'}), 404
        
        # Sort books by matching percentage (highest first)
        books.sort(key=lambda x: x.get('user_matching_percentage', 0), reverse=True)
            
        print(f"Returning {len(books)} books to client")
        print("=== End Search Request ===\n")
        
        return jsonify({'books': books})
        
    except Exception as e:
        print(f"Unexpected error during book search: {str(e)}")
        return jsonify({'error': 'An unexpected error occurred'}), 500

def calculate_user_matching_percentage(book, search_query, user_preferences):
    """
    Calculate user matching percentage (20-100%) based on:
    1. Search query relevance (40% weight)
    2. User preferences similarity (40% weight) 
    3. Book popularity/rating (20% weight)
    """
    try:
        total_score = 0
        weights = {'query': 0.4, 'preferences': 0.4, 'popularity': 0.2}
        
        # 1. Search query relevance (40% weight)
        query_score = calculate_query_relevance(book, search_query)
        total_score += query_score * weights['query']
        
        # 2. User preferences similarity (40% weight)
        if user_preferences:
            preference_score = calculate_preference_similarity(book, user_preferences)
            total_score += preference_score * weights['preferences']
        else:
            # If no preferences, give neutral score
            total_score += 0.5 * weights['preferences']
        
        # 3. Book popularity/rating (20% weight)
        popularity_score = calculate_popularity_score(book)
        total_score += popularity_score * weights['popularity']
        
        # Convert to percentage (20-100% range)
        percentage = max(20, min(100, int(total_score * 100)))
        return percentage
        
    except Exception as e:
        print(f"Error calculating matching percentage: {str(e)}")
        return 50  # Default neutral score

def calculate_query_relevance(book, search_query):
    """Calculate how well the book matches the search query"""
    try:
        # Combine book features for comparison
        book_text = f"{book.get('title', '')} {book.get('authors', '')} {book.get('categories', '')} {book.get('description', '')}".lower()
        search_terms = search_query.lower().split()
        
        # Calculate term frequency
        relevance_score = 0
        for term in search_terms:
            if term in book_text:
                # Give more weight to title matches
                if term in book.get('title', '').lower():
                    relevance_score += 0.4
                # Give weight to author matches
                elif term in book.get('authors', '').lower():
                    relevance_score += 0.3
                # Give weight to category matches
                elif term in book.get('categories', '').lower():
                    relevance_score += 0.2
                # Give weight to description matches
                elif term in book.get('description', '').lower():
                    relevance_score += 0.1
        
        # Normalize score
        return min(1.0, relevance_score)
        
    except Exception as e:
        print(f"Error calculating query relevance: {str(e)}")
        return 0.5

def calculate_preference_similarity(book, user_preferences):
    """Calculate similarity between book and user preferences"""
    try:
        # Combine book features for comparison
        book_features = f"{book.get('title', '')} {book.get('authors', '')} {book.get('categories', '')} {book.get('description', '')}"
        
        # Calculate similarity using TF-IDF
        from sklearn.feature_extraction.text import TfidfVectorizer
        from sklearn.metrics.pairwise import cosine_similarity
        
        # Create TF-IDF vectors
        tfidf = TfidfVectorizer(stop_words='english')
        try:
            tfidf_matrix = tfidf.fit_transform([book_features, user_preferences])
            similarity = cosine_similarity(tfidf_matrix[0:1], tfidf_matrix[1:2])[0][0]
            return float(similarity)
        except Exception:
            return 0.5
            
    except Exception as e:
        print(f"Error calculating preference similarity: {str(e)}")
        return 0.5

def calculate_popularity_score(book):
    """Calculate popularity score based on rating and ratings count"""
    try:
        rating = book.get('average_rating', 0)
        ratings_count = book.get('ratings_count', 0)
        
        # Normalize rating (0-5 scale to 0-1)
        rating_score = rating / 5.0
        
        # Normalize ratings count (log scale to handle large variations)
        import math
        if ratings_count > 0:
            count_score = min(1.0, math.log(ratings_count + 1) / math.log(10000))  # Normalize to 10k ratings
        else:
            count_score = 0
        
        # Combine rating and count scores
        popularity_score = (rating_score * 0.7) + (count_score * 0.3)
        return popularity_score
        
    except Exception as e:
        print(f"Error calculating popularity score: {str(e)}")
        return 0.5

@app.route('/api/recommend', methods=['POST'])
def get_recommendations():
    data = request.json
    user_id = data.get('user_id')
    book_id = data.get('book_id')
    user_preferences = data.get('preferences')
    n_recommendations = int(data.get('n', 8))
    
    if not user_id:
        return jsonify({'error': 'User ID is required'}), 400
    
    # Ensure user exists in database
    ensure_user_exists(user_id)
    
    try:
        # Get all available books for recommendations
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute('SELECT * FROM books')
        available_books = cursor.fetchall()
        cursor.close()
        conn.close()
        
        if not available_books:
            return jsonify({'error': 'No books available for recommendations'}), 404
        
        # Use the simple, reliable recommendation system
        recommended_books = simple_recommender.get_personalized_recommendations(
            user_id=user_id,
            available_books=available_books,
            n_recommendations=n_recommendations
        )
        
        # Add recommendation metadata
        for book in recommended_books:
            book['recommendation_type'] = 'simple_recommended'
            book['recommendation_score'] = 0.95  # Default high score for recommendations
        
        # Get user stats to determine if they're new
        user_stats = simple_recommender.get_user_stats(user_id)
        
        return jsonify({
            'books': recommended_books,
            'has_preferences': not user_stats.get('is_new_user', True),
            'is_new_user': user_stats.get('is_new_user', True),
            'user_stats': user_stats
        })
    except Exception as e:
        print(f"Error getting AI recommendations: {str(e)}")
        # Fallback to old system if AI system fails
        try:
            if user_preferences:
                update_user_preferences(user_id, user_preferences)
            else:
                user_preferences = get_user_preferences(user_id)
            
            recommendations = hybrid_recommender.recommend(
                user_id=user_id,
                user_preferences=user_preferences,
                book_id=book_id,
                n_recommendations=n_recommendations
            )
            
            conn = get_db_connection()
            cursor = conn.cursor(dictionary=True)
            recommended_books = []
            
            for book_id, score in recommendations:
                cursor.execute('SELECT * FROM books WHERE id = %s', (book_id,))
                book = cursor.fetchone()
                if book:
                    book['recommendation_score'] = float(score)
                    book['recommendation_type'] = 'fallback'
                    recommended_books.append(book)
            
            cursor.close()
            conn.close()
            
            return jsonify({
                'books': recommended_books,
                'has_preferences': bool(user_preferences),
                'is_new_user': True,
                'fallback_used': True
            })
        except Exception as fallback_error:
            print(f"Fallback recommendation system also failed: {str(fallback_error)}")
            return jsonify({'error': 'Failed to get recommendations'}), 500

@app.route('/api/books/<book_id>', methods=['GET'])
def get_book_details(book_id):
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    
    cursor.execute('SELECT * FROM books WHERE id = %s', (book_id,))
    book = cursor.fetchone()
    
    if not book:
        # Fetch from Google Books API if not in database
        book_data = search_google_books(f"id:{book_id}")
        if book_data.get('items'):
            enriched = process_book_data(book_data['items'][0])
            book = enriched.copy()
            # Save core fields to database
            cursor.execute('''
                INSERT INTO books (id, title, authors, description, 
                                 categories, average_rating, ratings_count, 
                                 thumbnail_url)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
            ''', (
                book['id'], book['title'], book['authors'],
                book['description'], book['categories'], book['average_rating'],
                book['ratings_count'], book['thumbnail_url']
            ))
            conn.commit()
    else:
        # Enrich existing DB record with access/buy/preview links from Google Books
        try:
            book_data = search_google_books(f"id:{book_id}")
            if book_data.get('items'):
                enriched = process_book_data(book_data['items'][0])
                link_keys = [
                    'preview_link','info_link','canonical_link','web_reader_link','buy_link',
                    'epub_available','pdf_available','epub_link','pdf_link'
                ]
                for k in link_keys:
                    book[k] = enriched.get(k)
        except Exception as e:
            print(f"Warning: could not enrich book details for {book_id}: {e}")
    
    cursor.close()
    conn.close()
    
    return jsonify(book)

@app.route('/api/interaction', methods=['POST'])
def record_interaction():
    """Record user interaction with a book"""
    data = request.get_json()
    user_id = data.get('user_id')
    book_id = data.get('book_id')
    interaction_type = data.get('type', 'view')
    rating = data.get('rating')
    
    if not all([user_id, book_id]):
        return jsonify({'error': 'Missing required fields'}), 400
    
    try:
        # Get book data for the interaction
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute('SELECT * FROM books WHERE id = %s', (book_id,))
        book_data = cursor.fetchone()
        cursor.close()
        conn.close()
        
        # Record interaction in simple recommendation system
        simple_recommender.record_user_interaction(
            user_id=user_id,
            book_id=book_id,
            interaction_type=interaction_type,
            book_data=book_data,
            rating=rating
        )
        
        return jsonify({'success': True, 'message': 'Interaction recorded'})
    except Exception as e:
        print(f"Error recording interaction: {str(e)}")
        return jsonify({'error': 'Failed to record interaction'}), 500

@app.route('/api/rate', methods=['POST'])
def rate_book():
    """Rate a book"""
    data = request.get_json()
    user_id = data.get('user_id')
    book_id = data.get('book_id')
    rating = data.get('rating')
    
    if not all([user_id, book_id, rating]):
        return jsonify({'error': 'Missing required fields'}), 400
    
    if not 1 <= rating <= 5:
        return jsonify({'error': 'Rating must be between 1 and 5'}), 400
    
    conn = get_db_connection()
    cursor = conn.cursor()
    
    try:
        cursor.execute('''
            INSERT INTO user_ratings (user_id, book_id, rating)
            VALUES (%s, %s, %s)
            ON DUPLICATE KEY UPDATE rating = %s
        ''', (user_id, book_id, rating, rating))
        conn.commit()
        
        # Update recommendation models
        update_recommender_models()
        
        # Also record interaction in AI recommendation system
        try:
            # Get book data for the interaction
            cursor.execute('SELECT * FROM books WHERE id = %s', (book_id,))
            book_data = cursor.fetchone()
            
            simple_recommender.record_user_interaction(
                user_id=user_id,
                book_id=book_id,
                interaction_type='rating',
                rating=rating
            )
        except Exception as ai_error:
            print(f"Warning: Failed to record rating interaction in AI system: {str(ai_error)}")
        
        return jsonify({'message': 'Rating saved successfully'})
    except mysql.connector.Error as err:
        return jsonify({'error': str(err)}), 500
    finally:
        cursor.close()
        conn.close()

@app.route('/api/user/stats/<user_id>')
def get_user_recommendation_stats(user_id):
    """Get user recommendation statistics and preferences"""
    try:
        user_stats = simple_recommender.get_user_stats(user_id)
        return jsonify(user_stats)
    except Exception as e:
        print(f"Error getting user stats: {str(e)}")
        return jsonify({'error': 'Failed to get user stats'}), 500

@app.route('/api/similar/<book_id>')
def get_similar_books(book_id):
    """Get similar books using simple content-based filtering"""
    n_recommendations = int(request.args.get('n', 5))
    
    try:
        # Get the target book
        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)
        
        cursor.execute("SELECT * FROM books WHERE id = %s", (book_id,))
        target_book = cursor.fetchone()
        
        if not target_book:
            return jsonify({"error": "Book not found"}), 404
        
        # Get all books for similarity calculation
        cursor.execute("SELECT * FROM books")
        all_books = cursor.fetchall()
        
        if len(all_books) < 2:
            return jsonify({"error": "Not enough books for similarity calculation"}), 400
        
        cursor.close()
        connection.close()
        
        # Use simple recommender for similar books (fallback to basic recommendations)
        recommendations = simple_recommender.get_recommendations_for_new_user(
            available_books=all_books,
            n_recommendations=n_recommendations + 1  # +1 to account for filtering out target book
        )
        
        # Filter out the target book
        recommendations = [book for book in recommendations if book.get('id') != book_id]
        
        if not recommendations:
            return jsonify({"error": "Could not generate similar book recommendations"}), 500
        
        return jsonify({"similar_books": recommendations})
        
    except Exception as e:
        print(f"Error getting similar books: {str(e)}")
        return jsonify({"error": "Internal server error"}), 500

def get_user_ratings(user_id):
    """Get all ratings for a user"""
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute('''
        SELECT book_id, rating 
        FROM user_ratings 
        WHERE user_id = %s
    ''', (user_id,))
    ratings = cursor.fetchall()
    cursor.close()
    conn.close()
    return ratings

def get_all_books():
    """Get all books from the database"""
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute('SELECT * FROM books')
    books = cursor.fetchall()
    cursor.close()
    conn.close()
    return books

def get_all_ratings():
    """Get all ratings from the database"""
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute('''
        SELECT user_id, book_id, rating 
        FROM user_ratings
    ''')
    ratings = cursor.fetchall()
    cursor.close()
    conn.close()
    return ratings

def update_recommender_models():
    """Update the simple recommendation model with latest data"""
    try:
        books = get_all_books()
        ratings = get_all_ratings()
        
        # Only update models if we have data
        if books and len(books) > 0:
            print(f"Updating simple recommender with {len(books)} books...")
            # The simple recommender doesn't need explicit fitting, it works with data on-demand
            print("Simple recommender is ready for use")
        else:
            print("No book data available for recommendations yet")
    except Exception as e:
        print(f"Error updating recommender models: {str(e)}")

def get_user_preferences(user_id):
    """Get user preferences from database"""
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute('SELECT genres, favorite_authors FROM user_preferences WHERE user_id = %s', (user_id,))
    result = cursor.fetchone()
    cursor.close()
    conn.close()
    return result

def update_user_preferences(user_id, preferences):
    """Update user preferences in database"""
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute('''
        INSERT INTO user_preferences (user_id, genres, favorite_authors)
        VALUES (%s, %s, %s)
        ON DUPLICATE KEY UPDATE
        genres = VALUES(genres),
        favorite_authors = VALUES(favorite_authors)
    ''', (
        user_id,
        json.dumps(preferences.get('genres', [])),
        json.dumps(preferences.get('favoriteAuthors', []))
    ))
    conn.commit()
    cursor.close()
    conn.close()

@app.route('/api/new-books', methods=['GET'])
def get_new_books():
    """Get newly published books from Google Books API, organized by genre"""
    try:
        print("=== Starting new books API call ===")
        
        # Define genres to search for
        genres = [
            "fiction",
            "mystery",
            "romance", 
            "science fiction",
            "fantasy",
            "thriller",
            "historical fiction",
            "nonfiction",
            "biography",
            "self-help",
            "business",
            "cooking",
            "travel",
            "philosophy",
            "psychology"
        ]
        
        all_books = []
        
        for genre in genres:
            try:
                print(f"Fetching {genre} books...")
                # Search for books in this genre with specific publication years (2024-2025)
                query = f"subject:{genre} after:2023"
                google_results = search_google_books(query, max_results=10)  # Get more books to ensure we have enough recent ones
                
                if 'error' in google_results:
                    print(f"Google Books API error for genre '{genre}': {google_results['error']}")
                    continue
                    
                if 'items' in google_results:
                    print(f"Found {len(google_results['items'])} books for genre: {genre}")
                    for book_data in google_results['items']:
                        try:
                            book = process_book_data(book_data)
                            
                            # Skip books with missing essential data
                            if not book['title'] or not book['authors']:
                                print(f"Skipping book {book.get('id', 'unknown')} due to missing data")
                                continue
                            
                            # Add publication date if available
                            volume_info = book_data.get('volumeInfo', {})
                            published_date = volume_info.get('publishedDate', '')
                            if published_date:
                                book['published_date'] = published_date
                                # Check if book is from 2024 or 2025
                                try:
                                    year = int(published_date[:4])
                                    if year < 2024:
                                        print(f"Skipping book '{book['title']}' from {year} (not recent enough)")
                                        continue
                                except:
                                    pass
                            else:
                                print(f"Book '{book['title']}' has no publication date, skipping")
                                continue
                            
                            # Add genre information
                            book['genre'] = genre.title()
                            
                            # Debug: Log thumbnail URL
                            print(f"Book '{book['title']}' processed with thumbnail: {book.get('thumbnail_url', 'NO_THUMBNAIL')}")
                            
                            # Store in database for future recommendations
                            conn = get_db_connection()
                            cursor = conn.cursor()
                            try:
                                cursor.execute('''
                                    INSERT IGNORE INTO books 
                                    (id, title, authors, description, categories, 
                                     average_rating, ratings_count, thumbnail_url)
                                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                                ''', (
                                    book['id'],
                                    book['title'],
                                    book['authors'],
                                    book['description'],
                                    book['categories'],
                                    book['average_rating'],
                                    book['ratings_count'],
                                    book['thumbnail_url']
                                ))
                                conn.commit()
                            except mysql.connector.Error as err:
                                print(f"Database error storing book {book['id']}: {err}")
                            finally:
                                cursor.close()
                                conn.close()
                            
                            all_books.append(book)
                            
                        except Exception as e:
                            print(f"Error processing book: {str(e)}")
                            continue
                else:
                    print(f"No books found for genre: {genre}")
                    
            except Exception as e:
                print(f"Error fetching books for genre '{genre}': {str(e)}")
                continue
        
        print(f"Total books collected: {len(all_books)}")
        
        # Remove duplicates based on book ID
        unique_books = {}
        for book in all_books:
            if book['id'] not in unique_books:
                unique_books[book['id']] = book
        
        books = list(unique_books.values())
        print(f"Unique books after deduplication: {len(books)}")
        
        # Sort by publication date (most recent first) and then by rating
        def sort_key(book):
            published_date = book.get('published_date', '')
            rating = book.get('average_rating', 0)
            # Extract year from published_date
            try:
                year = int(published_date[:4]) if published_date else 0
                month = int(published_date[5:7]) if len(published_date) > 6 else 0
                day = int(published_date[8:10]) if len(published_date) > 9 else 0
                # Create a sortable date value (YYYYMMDD format)
                date_value = year * 10000 + month * 100 + day
                return (-date_value, -rating)  # Negative for descending order
            except:
                return (0, -rating)
        
        books.sort(key=sort_key)
        
        # Group books by genre
        books_by_genre = {}
        for book in books:
            genre = book.get('genre', 'Other')
            if genre not in books_by_genre:
                books_by_genre[genre] = []
            books_by_genre[genre].append(book)
        
        # Take the top 4 most recent books per genre
        for genre in books_by_genre:
            books_by_genre[genre] = books_by_genre[genre][:4]
        
        # Flatten the books back to a list, maintaining genre order
        final_books = []
        for genre in sorted(books_by_genre.keys()):
            final_books.extend(books_by_genre[genre])
        
        # Take the top 24 books total (4 books × 6 genres = 24)
        final_books = final_books[:24]
        
        # Debug: Log final books with thumbnail info
        print("Final books being returned:")
        for i, book in enumerate(final_books[:3]):  # Log first 3 books
            print(f"  {i+1}. '{book['title']}' - thumbnail: {book.get('thumbnail_url', 'NO_THUMBNAIL')}")
        
        if not final_books:
            print("No valid books found after processing")
            print("=== End new books API call (no books) ===")
            return jsonify({'error': 'No books found'}), 404
            
        print(f"Returning {len(final_books)} books organized by genre")
        print("=== End new books API call (success) ===")
        return jsonify(final_books)
        
    except requests.exceptions.RequestException as e:
        print(f"Network error during Google Books API request: {str(e)}")
        print("=== End new books API call (network error) ===")
        return jsonify({'error': 'Failed to connect to Google Books API'}), 500
    except Exception as e:
        print(f"Unexpected error fetching new books: {str(e)}")
        print("=== End new books API call (unexpected error) ===")
        return jsonify({'error': 'An unexpected error occurred'}), 500

@app.route('/test')
def test_page():
    """Serve the test page for debugging"""
    return send_from_directory('.', 'test_search.html')

@app.route('/test-new-books')
def test_new_books_page():
    """Serve the new books test page for debugging"""
    return send_from_directory('.', 'test_new_books.html')

@app.route('/api/test-db')
def test_database():
    """Test database connection"""
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute('SELECT 1')
        result = cursor.fetchone()
        cursor.close()
        conn.close()
        
        return jsonify({
            'success': True,
            'database': 'Connected successfully',
            'test_result': result[0] if result else None
        })
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@app.route('/api/test-search')
def test_search():
    """Test endpoint to verify search functionality"""
    try:
        # Test Google Books API
        test_query = "python programming"
        print(f"Testing search with query: {test_query}")
        
        google_results = search_google_books(test_query, max_results=5)
        
        if 'error' in google_results:
            return jsonify({'error': 'Google Books API error', 'details': google_results['error']}), 500
            
        if 'items' not in google_results:
            return jsonify({'error': 'No items in response', 'response': google_results}), 500
            
        # Process first book
        if google_results['items']:
            book = process_book_data(google_results['items'][0])
            return jsonify({
                'success': True,
                'test_book': book,
                'total_items': len(google_results['items']),
                'api_key_valid': True,
                'sample_rating': f"{book.get('average_rating', 0):.1f} ({book.get('ratings_count', 0)} reviews)" if book.get('average_rating') else "No rating"
            })
        else:
            return jsonify({'error': 'No books found in test'}), 404
            
    except Exception as e:
        return jsonify({'error': 'Test failed', 'details': str(e)}), 500

@app.route('/api/test-new-books', methods=['GET'])
def test_new_books_simple():
    """Test endpoint that returns hardcoded books for frontend testing"""
    test_books = [
        # Fantasy (4 books) - 2024-2025
        {
            'id': 'test1',
            'title': 'The Midnight Library',
            'authors': 'Matt Haig',
            'description': 'Between life and death there is a library, and within that library, the shelves go on forever. Every book provides a chance to try another life you could have lived.',
            'average_rating': 4.2,
            'ratings_count': 1250,
            'published_date': '2024-08-13',
            'thumbnail_url': 'https://covers.openlibrary.org/b/id/10584090-L.jpg',
            'categories': 'Fiction, Fantasy',
            'genre': 'Fantasy'
        },
        {
            'id': 'test1b',
            'title': 'The Name of the Wind',
            'authors': 'Patrick Rothfuss',
            'description': 'A masterful epic fantasy about a legendary musician and magician.',
            'average_rating': 4.5,
            'ratings_count': 8900,
            'published_date': '2024-12-10',
            'thumbnail_url': 'https://covers.openlibrary.org/b/id/8231458-L.jpg',
            'categories': 'Fantasy, Fiction',
            'genre': 'Fantasy'
        },
        {
            'id': 'test1c',
            'title': 'The Way of Kings',
            'authors': 'Brandon Sanderson',
            'description': 'An epic fantasy novel set in a world of magic and political intrigue.',
            'average_rating': 4.6,
            'ratings_count': 12500,
            'published_date': '2025-03-05',
            'thumbnail_url': 'https://covers.openlibrary.org/b/id/8231459-L.jpg',
            'categories': 'Fantasy, Epic',
            'genre': 'Fantasy'
        },
        {
            'id': 'test1d',
            'title': 'The Lies of Locke Lamora',
            'authors': 'Scott Lynch',
            'description': 'A fantasy novel about a master thief and his crew in a city of crime.',
            'average_rating': 4.3,
            'ratings_count': 5600,
            'published_date': '2024-11-20',
            'thumbnail_url': 'https://covers.openlibrary.org/b/id/8231460-L.jpg',
            'categories': 'Fantasy, Crime',
            'genre': 'Fantasy'
        },
        
        # Science Fiction (4 books) - 2024-2025
        {
            'id': 'test2',
            'title': 'Klara and the Sun',
            'authors': 'Kazuo Ishiguro',
            'description': 'From the bestselling author of Never Let Me Go and The Remains of the Day, a stunning new novel about the wonders of artificial intelligence.',
            'average_rating': 3.9,
            'ratings_count': 890,
            'published_date': '2024-03-02',
            'thumbnail_url': 'https://covers.openlibrary.org/b/id/10584091-L.jpg',
            'categories': 'Fiction, Science Fiction',
            'genre': 'Science Fiction'
        },
        {
            'id': 'test3',
            'title': 'Project Hail Mary',
            'authors': 'Andy Weir',
            'description': 'Ryland Grace is the sole survivor on a desperate, last-chance mission—and if he fails, humanity and the Earth itself will perish.',
            'average_rating': 4.4,
            'ratings_count': 2100,
            'published_date': '2024-05-04',
            'thumbnail_url': 'https://covers.openlibrary.org/b/id/10584092-L.jpg',
            'categories': 'Science Fiction, Adventure',
            'genre': 'Science Fiction'
        },
        {
            'id': 'test2c',
            'title': 'Dune',
            'authors': 'Frank Herbert',
            'description': 'A masterpiece of science fiction about a desert planet and its valuable spice.',
            'average_rating': 4.7,
            'ratings_count': 15600,
            'published_date': '2025-04-01',
            'thumbnail_url': 'https://covers.openlibrary.org/b/id/8231461-L.jpg',
            'categories': 'Science Fiction, Epic',
            'genre': 'Science Fiction'
        },
        {
            'id': 'test2d',
            'title': 'Neuromancer',
            'authors': 'William Gibson',
            'description': 'The groundbreaking cyberpunk novel that defined a genre.',
            'average_rating': 4.1,
            'ratings_count': 4200,
            'published_date': '2024-09-15',
            'thumbnail_url': 'https://covers.openlibrary.org/b/id/8231462-L.jpg',
            'categories': 'Science Fiction, Cyberpunk',
            'genre': 'Science Fiction'
        },
        
        # Historical Fiction (4 books) - 2024-2025
        {
            'id': 'test4',
            'title': 'The Four Winds',
            'authors': 'Kristin Hannah',
            'description': 'From the number-one bestselling author of The Nightingale and The Great Alone comes a powerful American epic about love and heroism.',
            'average_rating': 4.1,
            'ratings_count': 1560,
            'published_date': '2024-02-02',
            'thumbnail_url': 'https://covers.openlibrary.org/b/id/10584093-L.jpg',
            'categories': 'Historical Fiction, Drama',
            'genre': 'Historical Fiction'
        },
        {
            'id': 'test4b',
            'title': 'The Nightingale',
            'authors': 'Kristin Hannah',
            'description': 'A powerful story of two sisters in Nazi-occupied France during World War II.',
            'average_rating': 4.6,
            'ratings_count': 8900,
            'published_date': '2024-07-30',
            'thumbnail_url': 'https://covers.openlibrary.org/b/id/10584094-L.jpg',
            'categories': 'Historical Fiction, War',
            'genre': 'Historical Fiction'
        },
        {
            'id': 'test4c',
            'title': 'All the Light We Cannot See',
            'authors': 'Anthony Doerr',
            'description': 'A Pulitzer Prize-winning novel about a blind French girl and a German boy whose paths collide in occupied France.',
            'average_rating': 4.3,
            'ratings_count': 11200,
            'published_date': '2025-03-10',
            'thumbnail_url': 'https://covers.openlibrary.org/b/id/10584095-L.jpg',
            'categories': 'Historical Fiction, War',
            'genre': 'Historical Fiction'
        },
        {
            'id': 'test4d',
            'title': 'The Book Thief',
            'authors': 'Markus Zusak',
            'description': 'Set during World War II in Germany, this novel follows a young girl who steals books and shares them with others.',
            'average_rating': 4.4,
            'ratings_count': 9800,
            'published_date': '2024-12-15',
            'thumbnail_url': 'https://covers.openlibrary.org/b/id/10584096-L.jpg',
            'categories': 'Historical Fiction, Young Adult',
            'genre': 'Historical Fiction'
        },
        
        # Thriller (4 books) - 2024-2025
        {
            'id': 'test7',
            'title': 'The Silent Patient',
            'authors': 'Alex Michaelides',
            'description': 'A psychological thriller about a woman who shoots her husband and then never speaks again.',
            'average_rating': 4.1,
            'ratings_count': 1950,
            'published_date': '2024-02-20',
            'thumbnail_url': 'https://covers.openlibrary.org/b/id/10584097-L.jpg',
            'categories': 'Thriller, Mystery',
            'genre': 'Thriller'
        },
        {
            'id': 'test7b',
            'title': 'Gone Girl',
            'authors': 'Gillian Flynn',
            'description': 'A psychological thriller about a woman who disappears on her fifth wedding anniversary.',
            'average_rating': 4.2,
            'ratings_count': 15600,
            'published_date': '2024-08-25',
            'thumbnail_url': 'https://covers.openlibrary.org/b/id/10584098-L.jpg',
            'categories': 'Thriller, Mystery',
            'genre': 'Thriller'
        },
        {
            'id': 'test7c',
            'title': 'The Girl on the Train',
            'authors': 'Paula Hawkins',
            'description': 'A psychological thriller about a woman who becomes entangled in a missing person investigation.',
            'average_rating': 3.9,
            'ratings_count': 8900,
            'published_date': '2025-03-08',
            'thumbnail_url': 'https://covers.openlibrary.org/b/id/10584099-L.jpg',
            'categories': 'Thriller, Mystery',
            'genre': 'Thriller'
        },
        {
            'id': 'test7d',
            'title': 'The Da Vinci Code',
            'authors': 'Dan Brown',
            'description': 'A thriller about a murder in the Louvre Museum and a religious mystery.',
            'average_rating': 3.8,
            'ratings_count': 23400,
            'published_date': '2024-11-12',
            'thumbnail_url': 'https://covers.openlibrary.org/b/id/10584100-L.jpg',
            'categories': 'Thriller, Mystery',
            'genre': 'Thriller'
        },
        
        # Romance (4 books) - 2024-2025
        {
            'id': 'test8',
            'title': 'The Seven Husbands of Evelyn Hugo',
            'authors': 'Taylor Jenkins Reid',
            'description': 'A reclusive Hollywood legend reveals her life story to an unknown journalist.',
            'average_rating': 4.2,
            'ratings_count': 2100,
            'published_date': '2024-03-15',
            'thumbnail_url': 'https://covers.openlibrary.org/b/id/10584101-L.jpg',
            'categories': 'Fiction, Romance',
            'genre': 'Romance'
        },
        {
            'id': 'test8b',
            'title': 'The Notebook',
            'authors': 'Nicholas Sparks',
            'description': 'A romantic novel about a couple whose love story spans decades.',
            'average_rating': 4.1,
            'ratings_count': 12300,
            'published_date': '2024-06-18',
            'thumbnail_url': 'https://covers.openlibrary.org/b/id/10584102-L.jpg',
            'categories': 'Romance, Fiction',
            'genre': 'Romance'
        },
        {
            'id': 'test8c',
            'title': 'Outlander',
            'authors': 'Diana Gabaldon',
            'description': 'A historical romance about a woman who travels back in time to 18th century Scotland.',
            'average_rating': 4.3,
            'ratings_count': 8900,
            'published_date': '2025-02-28',
            'thumbnail_url': 'https://covers.openlibrary.org/b/id/10584103-L.jpg',
            'categories': 'Romance, Historical Fiction',
            'genre': 'Romance'
        },
        {
            'id': 'test8d',
            'title': 'Pride and Prejudice',
            'authors': 'Jane Austen',
            'description': 'A classic romance about the relationship between Elizabeth Bennet and Mr. Darcy.',
            'average_rating': 4.5,
            'ratings_count': 18900,
            'published_date': '2024-09-22',
            'thumbnail_url': 'https://covers.openlibrary.org/b/id/10584104-L.jpg',
            'categories': 'Romance, Classic',
            'genre': 'Romance'
        },
        
        # Self-Help (4 books) - 2024-2025
        {
            'id': 'test9',
            'title': 'Atomic Habits',
            'authors': 'James Clear',
            'description': 'An easy and proven way to build good habits and break bad ones.',
            'average_rating': 4.5,
            'ratings_count': 3200,
            'published_date': '2024-01-05',
            'thumbnail_url': 'https://covers.openlibrary.org/b/id/10584105-L.jpg',
            'categories': 'Self-Help, Psychology',
            'genre': 'Self-Help'
        },
        {
            'id': 'test9b',
            'title': 'The Power of Now',
            'authors': 'Eckhart Tolle',
            'description': 'A guide to spiritual enlightenment and living in the present moment.',
            'average_rating': 4.2,
            'ratings_count': 7800,
            'published_date': '2024-10-14',
            'thumbnail_url': 'https://covers.openlibrary.org/b/id/10584106-L.jpg',
            'categories': 'Self-Help, Spirituality',
            'genre': 'Self-Help'
        },
        {
            'id': 'test9c',
            'title': 'The 7 Habits of Highly Effective People',
            'authors': 'Stephen R. Covey',
            'description': 'A comprehensive approach to solving personal and professional problems.',
            'average_rating': 4.3,
            'ratings_count': 15600,
            'published_date': '2025-03-01',
            'thumbnail_url': 'https://covers.openlibrary.org/b/id/10584107-L.jpg',
            'categories': 'Self-Help, Business',
            'genre': 'Self-Help'
        },
        {
            'id': 'test9d',
            'title': 'Mindset: The New Psychology of Success',
            'authors': 'Carol S. Dweck',
            'description': 'A book about the power of believing that you can improve.',
            'average_rating': 4.1,
            'ratings_count': 9200,
            'published_date': '2024-07-30',
            'thumbnail_url': 'https://covers.openlibrary.org/b/id/10584108-L.jpg',
            'categories': 'Self-Help, Psychology',
            'genre': 'Self-Help'
        }
    ]
    
    return jsonify(test_books)

if __name__ == '__main__':
    # Initialize database tables
    init_db()
    
    # Check if we have any books before initializing recommenders
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute('SELECT COUNT(*) FROM books')
    book_count = cursor.fetchone()[0]
    cursor.close()
    conn.close()
    
    if book_count > 0:
        print(f"Found {book_count} books in database, initializing recommender models...")
        update_recommender_models()
    else:
        print("No books in database yet. Recommender models will be initialized when books are added.")
    
    # Start the Flask application
    app.run(debug=Config.DEBUG) 