import json
import os
from datetime import datetime
from typing import Dict, List, Any, Optional
from collections import defaultdict

class SimpleRecommender:
    """
    Simple, reliable recommender that ALWAYS shows least rated books from new authors first
    """
    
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
                "new_authors": []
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
                "new_authors": []
            }
    
    def _save_data(self):
        """Save data to JSON file"""
        try:
            os.makedirs(os.path.dirname(self.data_file_path), exist_ok=True)
            with open(self.data_file_path, 'w', encoding='utf-8') as f:
                json.dump(self.data, f, indent=2, ensure_ascii=False)
        except Exception as e:
            print(f"Error saving recommendation data: {e}")
    
    def get_recommendations_for_new_user(self, available_books: List[Dict[str, Any]], n_recommendations: int = 8) -> List[Dict[str, Any]]:
        """
        ALWAYS get least rated books from new authors first - this is the core requirement
        """
        if not available_books:
            return []
        
        print(f"🔍 Finding least rated books from new authors...")
        print(f"📚 Total books available: {len(available_books)}")
        
        # Step 1: Count how many books each author has
        author_counts = defaultdict(int)
        for book in available_books:
            author = book.get('authors', 'Unknown')
            if author and author != 'Unknown':
                author_counts[author] += 1
        
        print(f"👥 Authors found: {len(author_counts)}")
        print(f"📊 Author book counts: {dict(list(author_counts.items())[:5])}...")  # Show first 5
        
        # Step 2: Sort books by rating count (ascending) - least rated first
        sorted_by_rating = sorted(available_books, key=lambda x: x.get('ratings_count', 0))
        
        # Step 3: Prioritize books from authors with 3 or fewer books (new authors)
        new_author_books = []
        established_author_books = []
        
        for book in sorted_by_rating:
            author = book.get('authors', 'Unknown')
            if author and author != 'Unknown':
                if author_counts[author] <= 3:  # New author (3 or fewer books)
                    new_author_books.append(book)
                else:
                    established_author_books.append(book)
            else:
                # Unknown author - treat as new author
                new_author_books.append(book)
        
        print(f"🆕 New author books found: {len(new_author_books)}")
        print(f"🏆 Established author books: {len(established_author_books)}")
        
        # Step 4: Build final recommendations - new authors first, then least rated
        final_recommendations = []
        
        # Add new author books first (these are already sorted by rating count)
        for book in new_author_books[:n_recommendations]:
            final_recommendations.append(book)
            if len(final_recommendations) >= n_recommendations:
                break
        
        # If we need more, add least rated books from established authors
        if len(final_recommendations) < n_recommendations:
            remaining = n_recommendations - len(final_recommendations)
            for book in established_author_books[:remaining]:
                final_recommendations.append(book)
        
        # Step 5: Update default recommendations in data file
        self.data["default_recommendations"]["least_rated_books"] = [
            {
                "id": book.get('id'),
                "title": book.get('title'),
                "authors": book.get('authors'),
                "rating_count": book.get('ratings_count', 0),
                "average_rating": book.get('average_rating', 0),
                "genre": book.get('genre', 'Unknown'),
                "is_new_author": author_counts.get(book.get('authors', 'Unknown'), 0) <= 3
            }
            for book in final_recommendations
        ]
        
        self.data["default_recommendations"]["new_authors"] = [
            {
                "author": author,
                "book_count": count,
                "books": [book.get('title') for book in available_books if book.get('authors') == author]
            }
            for author, count in sorted(author_counts.items(), key=lambda x: x[1])[:10]  # Top 10 new authors
            if count <= 3
        ]
        
        self._save_data()
        
        print(f"✅ Final recommendations: {len(final_recommendations)} books")
        print(f"📝 New author books in recommendations: {sum(1 for book in final_recommendations if author_counts.get(book.get('authors', 'Unknown'), 0) <= 3)}")
        
        return final_recommendations
    
    def get_personalized_recommendations(self, user_id: str, available_books: List[Dict[str, Any]], n_recommendations: int = 8) -> List[Dict[str, Any]]:
        """
        Get personalized recommendations, but ALWAYS prioritize least rated books from new authors
        """
        if user_id not in self.data["users"]:
            # New user - always get least rated books from new authors
            return self.get_recommendations_for_new_user(available_books, n_recommendations)
        
        user_data = self.data["users"][user_id]
        interactions = user_data.get("interactions", [])
        
        if not interactions:
            # User has no interactions - get least rated books from new authors
            return self.get_recommendations_for_new_user(available_books, n_recommendations)
        
        # User has interactions - combine personalization with new author priority
        print(f"🎯 Getting personalized recommendations for user {user_id}")
        
        # Get base recommendations (least rated from new authors)
        base_recommendations = self.get_recommendations_for_new_user(available_books, n_recommendations)
        
        # Analyze user preferences
        user_preferences = self._analyze_user_preferences(interactions)
        
        # Re-score based on user preferences while maintaining new author priority
        scored_recommendations = []
        for book in base_recommendations:
            score = self._calculate_personalized_score(book, user_preferences)
            scored_recommendations.append((book, score))
        
        # Sort by score (highest first) but keep new authors at top
        scored_recommendations.sort(key=lambda x: x[1], reverse=True)
        
        # Ensure new author books are still prioritized
        final_recommendations = []
        new_author_books = []
        other_books = []
        
        for book, score in scored_recommendations:
            author = book.get('authors', 'Unknown')
            author_count = sum(1 for b in available_books if b.get('authors') == author)
            
            if author_count <= 3:  # New author
                new_author_books.append(book)
            else:
                other_books.append(book)
        
        # Add new author books first, then others
        final_recommendations.extend(new_author_books)
        final_recommendations.extend(other_books)
        
        return final_recommendations[:n_recommendations]
    
    def _analyze_user_preferences(self, interactions: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Analyze user interactions to determine preferences"""
        preferences = {
            "genres": defaultdict(int),
            "authors": defaultdict(int),
            "rating_preferences": defaultdict(int)
        }
        
        for interaction in interactions:
            # Genre preferences
            if "genre" in interaction and interaction["genre"]:
                preferences["genres"][interaction["genre"]] += 1
            
            # Author preferences
            if "authors" in interaction and interaction["authors"]:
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
        
        return preferences
    
    def _calculate_personalized_score(self, book: Dict[str, Any], preferences: Dict[str, Any]) -> float:
        """Calculate personalized score while maintaining new author priority"""
        score = 0.0
        
        # Genre match
        book_genre = book.get('genre', '').lower()
        if book_genre in preferences["genres"]:
            score += preferences["genres"][book_genre] * 1.0
        
        # Author match
        book_authors = book.get('authors', '')
        if book_authors:
            book_authors = book_authors.lower()
            for author in preferences["authors"]:
                if author and author.lower() in book_authors:
                    score += preferences["authors"][author] * 0.5
        
        # Rating preference match
        book_rating = book.get('average_rating', 0)
        if book_rating >= 4 and preferences["rating_preferences"]["high_rated"] > 0:
            score += 0.3
        elif book_rating >= 3 and preferences["rating_preferences"]["medium_rated"] > 0:
            score += 0.2
        
        return score
    
    def record_user_interaction(self, user_id: str, book_id: str, interaction_type: str = "view", 
                               book_data: Optional[Dict[str, Any]] = None, rating: Optional[float] = None):
        """Record user interaction with a book"""
        if user_id not in self.data["users"]:
            self.data["users"][user_id] = {
                "created_at": datetime.now().isoformat(),
                "interactions": [],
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
                "average_rating": book_data.get('average_rating'),
                "ratings_count": book_data.get('ratings_count')
            })
        
        user_data["interactions"].append(interaction)
        user_data["last_active"] = datetime.now().isoformat()
        
        # Update global stats
        self.data["global_stats"]["total_interactions"] += 1
        self.data["global_stats"]["total_users"] = len(self.data["users"])
        self.data["global_stats"]["last_updated"] = datetime.now().isoformat()
        
        self._save_data()
    
    def get_user_stats(self, user_id: str) -> Dict[str, Any]:
        """Get user statistics"""
        if user_id not in self.data["users"]:
            return {"is_new_user": True}
        
        user_data = self.data["users"][user_id]
        interactions = user_data.get("interactions", [])
        
        stats = {
            "is_new_user": False,
            "total_interactions": len(interactions),
            "created_at": user_data.get("created_at"),
            "last_active": user_data.get("last_active")
        }
        
        return stats
    
    def get_global_stats(self) -> Dict[str, Any]:
        """Get global recommendation system statistics"""
        return self.data["global_stats"] 