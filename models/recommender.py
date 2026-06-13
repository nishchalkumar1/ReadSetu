import numpy as np
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from sentence_transformers import SentenceTransformer
from lightfm import LightFM
from lightfm.data import Dataset
from surprise import SVD
from surprise import Dataset as SurpriseDataset
from surprise import Reader
import nltk
from nltk.tokenize import word_tokenize
from nltk.corpus import stopwords
import torch
import json
import logging
import re
import random

# Download required NLTK data
try:
    nltk.download('punkt', quiet=True)
    nltk.download('stopwords', quiet=True)
except Exception as e:
    print(f"Warning: Could not download NLTK data: {str(e)}")

class ContentBasedRecommender:
    def __init__(self):
        self.vectorizer = TfidfVectorizer(
            stop_words='english',
            max_features=5000,
            ngram_range=(1, 2)
        )
        self.book_ids = []
        self.book_features = None
        self.feature_matrix = None
        
    def _preprocess_text(self, text):
        """Preprocess text for better recommendations"""
        if not text:
            return ""
            
        try:
            # Basic text cleaning
            text = text.lower()
            text = ' '.join(text.split())  # Normalize whitespace
            
            # Remove special characters but keep important ones
            text = re.sub(r'[^\w\s.,!?-]', ' ', text)
            text = re.sub(r'\s+', ' ', text).strip()
            
            return text
        except Exception as e:
            print(f"Warning: Error preprocessing text: {str(e)}")
            return text
    
    def fit(self, books_data):
        """Fit the recommender with book data"""
        if not books_data:
            print("Warning: No books data provided for fitting")
            return
            
        try:
            # Extract book IDs and prepare text features
            self.book_ids = []
            book_texts = []
            
            for book in books_data:
                if not isinstance(book, dict):
                    continue
                    
                book_id = book.get('id')
                if not book_id:
                    continue
                    
                # Combine relevant text fields
                title = self._preprocess_text(book.get('title', ''))
                authors = self._preprocess_text(book.get('authors', ''))
                description = self._preprocess_text(book.get('description', ''))
                categories = self._preprocess_text(book.get('categories', ''))
                
                # Combine all text features
                book_text = f"{title} {authors} {description} {categories}"
                if book_text.strip():
                    self.book_ids.append(book_id)
                    book_texts.append(book_text)
            
            if not book_texts:
                print("Warning: No valid book texts found for fitting")
                return
                
            # Create feature matrix
            self.feature_matrix = self.vectorizer.fit_transform(book_texts)
            print(f"Successfully fitted content-based recommender with {len(self.book_ids)} books")
            
        except Exception as e:
            print(f"Error fitting content-based recommender: {str(e)}")
            self.book_ids = []
            self.feature_matrix = None
    
    def recommend(self, book_id=None, n_recommendations=5):
        """Get content-based recommendations"""
        if not self.feature_matrix or not self.book_ids:
            print("Warning: Recommender not fitted or no books available")
            return []
            
        try:
            if book_id and book_id in self.book_ids:
                # Get recommendations based on a specific book
                book_idx = self.book_ids.index(book_id)
                book_vector = self.feature_matrix[book_idx]
                similarities = cosine_similarity(book_vector, self.feature_matrix).flatten()
                
                # Get top N similar books (excluding the input book)
                similar_indices = similarities.argsort()[::-1][1:n_recommendations+1]
                return [(self.book_ids[idx], float(similarities[idx])) 
                        for idx in similar_indices]
            else:
                # Return random popular books if no book_id provided
                random_indices = random.sample(range(len(self.book_ids)), 
                                            min(n_recommendations, len(self.book_ids)))
                return [(self.book_ids[idx], 0.5) for idx in random_indices]
                
        except Exception as e:
            print(f"Error getting content-based recommendations: {str(e)}")
            return []

class CollaborativeRecommender:
    def __init__(self):
        self.model = SVD(n_factors=100, n_epochs=20, lr_all=0.005, reg_all=0.02)
        self.lightfm_model = LightFM(loss='warp', learning_rate=0.05)
        self.dataset = Dataset()
        self.user_mapping = {}
        self.item_mapping = {}
        self.reverse_user_mapping = {}
        self.reverse_item_mapping = {}
        self.interaction_matrix = None
        
    def fit(self, ratings_data):
        """Fit the collaborative filtering model with user ratings"""
        # Prepare data for Surprise
        reader = Reader(rating_scale=(1, 5))
        surprise_data = SurpriseDataset.load_from_df(
            pd.DataFrame(ratings_data), 
            reader
        )
        trainset = surprise_data.build_full_trainset()
        self.model.fit(trainset)
        
        # Prepare data for LightFM
        users = list(set(r['user_id'] for r in ratings_data))
        items = list(set(r['book_id'] for r in ratings_data))
        
        # Create mappings
        self.user_mapping = {user: idx for idx, user in enumerate(users)}
        self.item_mapping = {item: idx for idx, item in enumerate(items)}
        self.reverse_user_mapping = {idx: user for user, idx in self.user_mapping.items()}
        self.reverse_item_mapping = {idx: item for item, idx in self.item_mapping.items()}
        
        # Create interaction matrix
        self.interaction_matrix = np.zeros((len(users), len(items)))
        for rating in ratings_data:
            user_idx = self.user_mapping[rating['user_id']]
            item_idx = self.item_mapping[rating['book_id']]
            self.interaction_matrix[user_idx, item_idx] = rating['rating']
        
        # Fit LightFM model
        self.lightfm_model.fit(
            self.interaction_matrix,
            epochs=30,
            num_threads=4
        )
    
    def recommend(self, user_id, n_recommendations=5):
        """Get collaborative filtering recommendations for a user"""
        if user_id not in self.user_mapping:
            return []
            
        user_idx = self.user_mapping[user_id]
        
        # Get predictions from both models
        # SVD predictions
        svd_predictions = []
        for item_idx in range(len(self.item_mapping)):
            if self.interaction_matrix[user_idx, item_idx] == 0:  # Only predict for unrated items
                pred = self.model.predict(
                    user_id, 
                    self.reverse_item_mapping[item_idx]
                )
                svd_predictions.append((item_idx, pred))
        
        # LightFM predictions
        lightfm_scores = self.lightfm_model.predict(
            user_idx,
            np.arange(len(self.item_mapping))
        )
        
        # Combine predictions
        combined_scores = {}
        for item_idx, svd_pred in svd_predictions:
            lightfm_score = lightfm_scores[item_idx]
            combined_scores[item_idx] = 0.6 * svd_pred + 0.4 * lightfm_score
        
        # Get top N recommendations
        top_items = sorted(
            combined_scores.items(),
            key=lambda x: x[1],
            reverse=True
        )[:n_recommendations]
        
        return [(self.reverse_item_mapping[item_idx], score) 
                for item_idx, score in top_items]

class HybridRecommender:
    def __init__(self):
        self.content_recommender = ContentBasedRecommender()
        self.collaborative_recommender = CollaborativeRecommender()
        self.alpha = 0.5  # Default weight for content-based vs collaborative recommendations
        self.preference_weight = 0.7  # Weight for user preferences
        
    def fit(self, books_data, ratings_data):
        """Fit both recommendation models"""
        self.content_recommender.fit(books_data)
        self.collaborative_recommender.fit(ratings_data)
    
    def _calculate_preference_similarity(self, book, user_preferences):
        """Calculate similarity between book and user preferences"""
        if not user_preferences:
            return 0.0
            
        # Combine book features for comparison
        book_features = f"{book.get('title', '')} {book.get('authors', '')} {book.get('categories', '')} {book.get('description', '')}"
        
        # Calculate similarity using TF-IDF
        from sklearn.feature_extraction.text import TfidfVectorizer
        from sklearn.metrics.pairwise import cosine_similarity
        import numpy as np
        
        # Create TF-IDF vectors
        tfidf = TfidfVectorizer(stop_words='english')
        try:
            tfidf_matrix = tfidf.fit_transform([book_features, user_preferences])
            similarity = cosine_similarity(tfidf_matrix[0:1], tfidf_matrix[1:2])[0][0]
            return float(similarity)
        except:
            return 0.0
    
    def recommend(self, user_id, user_preferences=None, book_id=None, n_recommendations=5):
        """Get hybrid recommendations for a user with preference-based prioritization"""
        recommendations = []
        
        # For new users or when no preferences are provided
        if not user_id or user_id not in self.collaborative_recommender.user_mapping:
            if book_id:
                # If a book is provided, use content-based recommendations
                content_recs = dict(self.content_recommender.recommend(
                    book_id, 
                    n_recommendations=n_recommendations * 2  # Get more recommendations to filter
                ))
                recommendations = [(bid, score) for bid, score in content_recs.items()]
            else:
                # If no book is provided, return popular books
                return self._get_popular_books(n_recommendations)
        else:
            # Get collaborative recommendations
            collab_recs = dict(self.collaborative_recommender.recommend(
                user_id,
                n_recommendations=n_recommendations * 2
            ))
            
            # Get content-based recommendations if a book is provided
            content_recs = {}
            if book_id:
                content_recs = dict(self.content_recommender.recommend(
                    book_id,
                    n_recommendations=n_recommendations * 2
                ))
            
            # Combine recommendations with weights
            combined_scores = {}
            for book_id in set(list(collab_recs.keys()) + list(content_recs.keys())):
                collab_score = collab_recs.get(book_id, 0)
                content_score = content_recs.get(book_id, 0)
                
                # Calculate combined score
                if content_score > 0:
                    combined_score = (self.alpha * content_score + 
                                    (1 - self.alpha) * collab_score)
                else:
                    combined_score = collab_score
                
                combined_scores[book_id] = combined_score
            
            recommendations = [(bid, score) for bid, score in combined_scores.items()]
        
        # If user preferences are provided, adjust scores based on preference similarity
        if user_preferences and recommendations:
            # Get book details for preference matching
            from app import get_db_connection
            conn = get_db_connection()
            cursor = conn.cursor(dictionary=True)
            
            adjusted_recommendations = []
            for book_id, score in recommendations:
                cursor.execute('SELECT * FROM books WHERE id = %s', (book_id,))
                book = cursor.fetchone()
                if book:
                    # Calculate preference similarity
                    pref_similarity = self._calculate_preference_similarity(book, user_preferences)
                    
                    # Adjust score based on preference similarity
                    adjusted_score = (score * (1 - self.preference_weight) + 
                                    pref_similarity * self.preference_weight)
                    adjusted_recommendations.append((book_id, adjusted_score))
            
            cursor.close()
            conn.close()
            
            # Sort by adjusted scores
            recommendations = sorted(adjusted_recommendations, 
                                  key=lambda x: x[1], 
                                  reverse=True)[:n_recommendations]
        else:
            # Sort by original scores
            recommendations = sorted(recommendations, 
                                  key=lambda x: x[1], 
                                  reverse=True)[:n_recommendations]
        
        return recommendations
    
    def _get_popular_books(self, n_recommendations=5):
        """Get popular books based on ratings and ratings count"""
        from app import get_db_connection
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        
        cursor.execute('''
            SELECT id, 
                   (average_rating * ratings_count) as popularity_score
            FROM books 
            WHERE ratings_count > 0
            ORDER BY popularity_score DESC 
            LIMIT %s
        ''', (n_recommendations,))
        
        popular_books = [(row['id'], row['popularity_score']) 
                        for row in cursor.fetchall()]
        
        cursor.close()
        conn.close()
        
        return popular_books
    
    def update_weights(self, alpha=None, preference_weight=None):
        """Update the weights for different recommendation components"""
        if alpha is not None:
            self.alpha = max(0.0, min(1.0, alpha))
        if preference_weight is not None:
            self.preference_weight = max(0.0, min(1.0, preference_weight)) 