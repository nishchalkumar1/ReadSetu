import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

class Config:
    # Database Configuration
    MYSQL_HOST = os.getenv('MYSQL_HOST', 'localhost')
    MYSQL_USER = os.getenv('MYSQL_USER', 'root')
    MYSQL_PASSWORD = os.getenv('MYSQL_PASSWORD', 'nksql8899')  # Make sure this matches your MySQL password
    MYSQL_DATABASE = os.getenv('MYSQL_DATABASE', 'book_recommender_db')
    
    # API Keys (set these in your .env file - never hardcode secrets)
    OPENAI_API_KEY = os.getenv('OPENAI_API_KEY', '')
    GOOGLE_BOOKS_API_KEY = os.getenv('GOOGLE_BOOKS_API_KEY', '')
    
    # Flask Configuration
    SECRET_KEY = os.getenv('FLASK_SECRET_KEY', os.urandom(24))
    DEBUG = os.getenv('FLASK_DEBUG', 'True').lower() == 'true'
    
    # Application Settings
    MAX_RECOMMENDATIONS = 10
    BOOKS_PER_PAGE = 20
    SIMILARITY_THRESHOLD = 0.7 