import json
import os
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional
import random
from collections import defaultdict

class AIRecommender:
    def __init__(self, data_file_path: str = "data/recommendation.json"):
        self.data_file_path = data_file_path
        self.data = self._load_data()
        self._ensure_data_structure()
    
    def _load_data(self) -> Dict[str, Any]:
        """Load recommendation data from JSON file"""
        try:
            if os.path.exists(self.data_file_path):
                with open(self.data_file_path, 'r', encoding='utf-8') as f:
                    return json.load(f)
            else:
                return self._create_default_data()
        except Exception as e:
            print(f"Error loading recommendation data: {e}")
            return self._create_default_data()
    
    def _create_default_data(self) -> Dict[str, Any]:
        """Create default data structure"""
        return {
            "users": {},
            "global_stats": {
                "total_interactions": 0,
                "total_users": 0,
                "last_updated": datetime.now().isoformat()
            },
            "default_recommendations": {
                "least_rated_books": [],
                "new_authors": [],
                "trending_books": []
            }
        }
    
    def _ensure_data_structure(self):
        """Ensure all required data structures exist"""
        if "users" not in self.data:
            self.data["users"] = {}
        if "global_stats" not in self.data:
            self.data["global_stats"] = {
                "total_interactions": 0,
                "total_users": 0,
                "last_updated": datetime.now().isoformat()
            }
        if "default_recommendations" not in self.data:
            self.data["default_recommendations"] = {
                "least_rated_books": [],
                "new_authors": [],
                "trending_books": []
            }
    
    def _save_data(self):
        """Save data to JSON file"""
        try:
            os.makedirs(os.path.dirname(self.data_file_path), exist_ok=True)
            with open(self.data_file_path, 'w', encoding='utf-8') as f:
                json.dump(self.data, f, indent=2, ensure_ascii=False)
        except Exception as e:
            print(f"Error saving recommendation data: {e}")
    
    def _update_global_stats(self):
        """Update global statistics"""
        self.data["global_stats"]["last_updated"] = datetime.now().isoformat()
        self.data["global_stats"]["total_users"] = len(self.data["users"])
    
    def get_recommendations_for_new_user(self, available_books: List[Dict[str, Any]], n_recommendations: int = 8) -> List[Dict[str, Any]]:
        """
        Get recommendations for new users (least rated books with new authors)
        """
        if not available_books:
            return []
        
        # Sort books by rating count (ascending) and then by average rating (ascending)
        sorted_books = sorted(available_books, key=lambda x: (
            x.get('ratings_count', 0),
            x.get('average_rating', 0)
        ))
        
        # Get least rated books
        least_rated = sorted_books[:n_recommendations * 2]  # Get more to filter by new authors
        
        # Filter for books with new/lesser-known authors
        new_author_books = []
        author_counts = defaultdict(int)
        
        # Count how many books each author has
        for book in available_books:
            author = book.get('authors', 'Unknown')
            if author:  # Make sure author is not None
                author_counts[author] += 1
        
        # Prioritize books from authors with fewer books
        for book in least_rated:
            author = book.get('authors', 'Unknown')
            if author and author_counts[author] <= 3:  # Author has 3 or fewer books
                new_author_books.append(book)
                if len(new_author_books) >= n_recommendations:
                    break
        
        # If we don't have enough new author books, fill with least rated
        if len(new_author_books) < n_recommendations:
            remaining = n_recommendations - len(new_author_books)
            for book in least_rated:
                if book not in new_author_books:
                    new_author_books.append(book)
                    remaining -= 1
                    if remaining <= 0:
                        break
        
        # Update default recommendations
        self.data["default_recommendations"]["least_rated_books"] = [
            {
                "id": book.get('id'),
                "title": book.get('title'),
                "authors": book.get('authors'),
                "rating_count": book.get('ratings_count', 0),
                "average_rating": book.get('average_rating', 0)
            }
            for book in new_author_books[:n_recommendations]
        ]
        
        self._save_data()
        return new_author_books[:n_recommendations]
    
    def get_personalized_recommendations(self, user_id: str, available_books: List[Dict[str, Any]], n_recommendations: int = 8) -> List[Dict[str, Any]]:
        """
        Get personalized recommendations based on user interaction history
        """
        if user_id not in self.data["users"]:
            return self.get_recommendations_for_new_user(available_books, n_recommendations)
        
        user_data = self.data["users"][user_id]
        interactions = user_data.get("interactions", [])
        
        if not interactions:
            return self.get_recommendations_for_new_user(available_books, n_recommendations)
        
        # Analyze user preferences
        preferences = self._analyze_user_preferences(interactions)
        
        # Score books based on preferences
        scored_books = []
        for book in available_books:
            score = self._calculate_book_score(book, preferences)
            scored_books.append((book, score))
        
        # Sort by score and return top recommendations
        scored_books.sort(key=lambda x: x[1], reverse=True)
        recommendations = [book for book, score in scored_books[:n_recommendations]]
        
        return recommendations
    
    def _analyze_user_preferences(self, interactions: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Analyze user interactions to determine preferences"""
        preferences = {
            "genres": defaultdict(int),
            "authors": defaultdict(int),
            "rating_preferences": defaultdict(int),
            "interaction_types": defaultdict(int)
        }
        
        for interaction in interactions:
            # Genre preferences
            if "genre" in interaction:
                preferences["genres"][interaction["genre"]] += 1
            
            # Author preferences
            if "authors" in interaction:
                preferences["authors"][interaction["authors"]] += 1
            
            # Rating preferences
            if "rating" in interaction and interaction["rating"] is not None:
                rating = interaction["rating"]
                if rating >= 4:
                    preferences["rating_preferences"]["high_rated"] += 1
                elif rating >= 3:
                    preferences["rating_preferences"]["medium_rated"] += 1
                else:
                    preferences["rating_preferences"]["low_rated"] += 1
            
            # Interaction type preferences
            interaction_type = interaction.get("type", "view")
            preferences["interaction_types"][interaction_type] += 1
        
        return preferences
    
    def _calculate_book_score(self, book: Dict[str, Any], preferences: Dict[str, Any]) -> float:
        """Calculate how well a book matches user preferences"""
        score = 0.0
        
        # Genre match
        book_genre = book.get('genre', '').lower()
        if book_genre in preferences["genres"]:
            score += preferences["genres"][book_genre] * 2.0
        
        # Author match
        book_authors = book.get('authors', '')
        if book_authors:  # Make sure authors is not None
            book_authors = book_authors.lower()
            for author in preferences["authors"]:
                if author and author.lower() in book_authors:
                    score += preferences["authors"][author] * 1.5
        
        # Rating preference match
        book_rating = book.get('average_rating', 0)
        if book_rating >= 4 and preferences["rating_preferences"]["high_rated"] > 0:
            score += 1.0
        elif book_rating >= 3 and preferences["rating_preferences"]["medium_rated"] > 0:
            score += 0.5
        
        # Recency bonus (newer books get slight bonus)
        if book.get('published_date'):
            try:
                pub_date = datetime.fromisoformat(book['published_date'].replace('Z', '+00:00'))
                if pub_date > datetime.now() - timedelta(days=365):
                    score += 0.3
            except:
                pass
        
        return score
    
    def record_user_interaction(self, user_id: str, book_id: str, interaction_type: str = "view", 
                               book_data: Optional[Dict[str, Any]] = None, rating: Optional[float] = None):
        """
        Record user interaction with a book
        """
        if user_id not in self.data["users"]:
            self.data["users"][user_id] = {
                "created_at": datetime.now().isoformat(),
                "interactions": [],
                "preferences": {},
                "last_active": datetime.now().isoformat()
            }
        
        user_data = self.data["users"][user_id]
        
        # Create interaction record
        interaction = {
            "book_id": book_id,
            "type": interaction_type,
            "timestamp": datetime.now().isoformat(),
            "rating": rating
        }
        
        # Add book data if provided
        if book_data:
            interaction.update({
                "title": book_data.get('title'),
                "authors": book_data.get('authors'),
                "genre": book_data.get('genre'),
                "categories": book_data.get('categories'),
                "average_rating": book_data.get('average_rating'),
                "ratings_count": book_data.get('ratings_count')
            })
        
        user_data["interactions"].append(interaction)
        user_data["last_active"] = datetime.now().isoformat()
        
        # Update global stats
        self.data["global_stats"]["total_interactions"] += 1
        
        # Update user preferences based on this interaction
        self._update_user_preferences(user_id, interaction)
        
        self._update_global_stats()
        self._save_data()
    
    def _update_user_preferences(self, user_id: str, interaction: Dict[str, Any]):
        """Update user preferences based on interaction"""
        user_data = self.data["users"][user_id]
        
        if "preferences" not in user_data:
            user_data["preferences"] = {}
        
        # Update genre preferences
        if "genre" in interaction:
            genre = interaction["genre"]
            if "genres" not in user_data["preferences"]:
                user_data["preferences"]["genres"] = {}
            user_data["preferences"]["genres"][genre] = user_data["preferences"]["genres"].get(genre, 0) + 1
        
        # Update author preferences
        if "authors" in interaction:
            authors = interaction["authors"]
            if "authors" not in user_data["preferences"]:
                user_data["preferences"]["authors"] = {}
            user_data["preferences"]["authors"][authors] = user_data["preferences"]["authors"].get(authors, 0) + 1
        
        # Update rating preferences
        if "rating" in interaction and interaction["rating"] is not None:
            rating = interaction["rating"]
            if "rating_preferences" not in user_data["preferences"]:
                user_data["preferences"]["rating_preferences"] = {}
            
            if rating >= 4:
                user_data["preferences"]["rating_preferences"]["high_rated"] = user_data["preferences"]["rating_preferences"].get("high_rated", 0) + 1
            elif rating >= 3:
                user_data["preferences"]["rating_preferences"]["medium_rated"] = user_data["preferences"]["rating_preferences"].get("medium_rated", 0) + 1
            else:
                user_data["preferences"]["rating_preferences"]["low_rated"] = user_data["preferences"]["rating_preferences"].get("low_rated", 0) + 1
    
    def get_user_stats(self, user_id: str) -> Dict[str, Any]:
        """Get user statistics and preferences"""
        if user_id not in self.data["users"]:
            return {"is_new_user": True}
        
        user_data = self.data["users"][user_id]
        interactions = user_data.get("interactions", [])
        
        stats = {
            "is_new_user": False,
            "total_interactions": len(interactions),
            "created_at": user_data.get("created_at"),
            "last_active": user_data.get("last_active"),
            "preferences": user_data.get("preferences", {}),
            "interaction_types": defaultdict(int)
        }
        
        # Count interaction types
        for interaction in interactions:
            interaction_type = interaction.get("type", "view")
            stats["interaction_types"][interaction_type] += 1
        
        return stats
    
    def get_global_stats(self) -> Dict[str, Any]:
        """Get global recommendation system statistics"""
        return self.data["global_stats"]
    
    def cleanup_old_data(self, days_to_keep: int = 365):
        """Clean up old interaction data to prevent file from growing too large"""
        cutoff_date = datetime.now() - timedelta(days=days_to_keep)
        
        for user_id in list(self.data["users"].keys()):
            user_data = self.data["users"][user_id]
            interactions = user_data.get("interactions", [])
            
            # Filter out old interactions
            filtered_interactions = []
            for interaction in interactions:
                try:
                    interaction_date = datetime.fromisoformat(interaction["timestamp"].replace('Z', '+00:00'))
                    if interaction_date > cutoff_date:
                        filtered_interactions.append(interaction)
                except:
                    # Keep interaction if date parsing fails
                    filtered_interactions.append(interaction)
            
            user_data["interactions"] = filtered_interactions
            
            # Remove user if no interactions remain
            if not filtered_interactions:
                del self.data["users"][user_id]
        
        self._update_global_stats()
        self._save_data() 