# 🤖 AI Recommendation System

## Overview

This project now includes a sophisticated AI-powered recommendation system that provides personalized book recommendations based on user interactions and preferences. The system automatically adapts from showing hidden gems to new users to providing highly personalized recommendations for returning users.

## 🚀 Key Features

### For New Users
- **Hidden Gems Discovery**: Automatically recommends books with the least ratings from new/lesser-known authors
- **New Author Focus**: Prioritizes books from authors with 3 or fewer published works
- **Quality Assurance**: Still considers book ratings to ensure quality recommendations

### For Returning Users
- **Personalized Recommendations**: Analyzes user interaction history to provide tailored suggestions
- **Preference Learning**: Tracks and learns from:
  - Genre preferences
  - Author preferences
  - Rating patterns
  - Interaction types (view, rating, bookmark, etc.)
- **Dynamic Scoring**: Uses sophisticated algorithms to score books based on user preferences

## 🏗️ System Architecture

### Core Components

1. **AIRecommender Class** (`models/ai_recommender.py`)
   - Main recommendation engine
   - User preference analysis
   - Interaction tracking
   - Data persistence

2. **Data Storage** (`data/recommendation.json`)
   - User interaction history
   - Preference data
   - Global statistics
   - Default recommendations

3. **API Endpoints**
   - `/api/recommend` - Get personalized recommendations
   - `/api/interaction` - Record user interactions
   - `/api/user/stats/<user_id>` - Get user statistics

### Data Flow

```
User Action → API Call → AI Recommender → Update Preferences → Save to JSON → Future Recommendations
```

## 📊 How It Works

### 1. New User Experience
```
New User Visits → System Identifies New User → 
Recommends Least Rated Books + New Authors → 
User Interacts with Books → System Learns Preferences
```

### 2. Returning User Experience
```
Returning User → System Loads Interaction History → 
Analyzes Preferences → Scores Available Books → 
Returns Top Matches Based on Learned Preferences
```

### 3. Preference Learning
The system tracks:
- **Genre Affinity**: Which genres the user interacts with most
- **Author Preference**: Favorite authors and similar authors
- **Rating Patterns**: High-rated vs. low-rated book preferences
- **Interaction Types**: View, rating, bookmark, and search patterns

## 🔧 Technical Implementation

### Algorithm Details

#### New User Recommendations
```python
# Sort by rating count (ascending) then by average rating
sorted_books = sorted(books, key=lambda x: (
    x.get('ratings_count', 0),
    x.get('average_rating', 0)
))

# Prioritize books from authors with fewer books
for book in least_rated:
    if author_counts[book['authors']] <= 3:
        new_author_books.append(book)
```

#### Personalized Scoring
```python
score = 0.0

# Genre match (weight: 2.0)
if book_genre in user_preferences["genres"]:
    score += user_preferences["genres"][book_genre] * 2.0

# Author match (weight: 1.5)
if author in user_preferences["authors"]:
    score += user_preferences["authors"][author] * 1.5

# Rating preference match
if book_rating >= 4 and user_prefers_high_rated:
    score += 1.0

# Recency bonus
if book_is_recent:
    score += 0.3
```

### Data Structure

```json
{
  "users": {
    "user_id": {
      "created_at": "2024-01-01T00:00:00Z",
      "interactions": [
        {
          "book_id": "book123",
          "type": "view",
          "timestamp": "2024-01-01T00:00:00Z",
          "rating": 4,
          "title": "Book Title",
          "authors": "Author Name",
          "genre": "Fantasy"
        }
      ],
      "preferences": {
        "genres": {"Fantasy": 3, "Mystery": 1},
        "authors": {"Author Name": 2},
        "rating_preferences": {"high_rated": 2}
      }
    }
  },
  "global_stats": {
    "total_interactions": 150,
    "total_users": 25,
    "last_updated": "2024-01-01T00:00:00Z"
  }
}
```

## 🧪 Testing

Run the test script to verify the system:

```bash
python test_ai_recommender.py
```

This will test:
- New user recommendations
- Interaction recording
- Personalized recommendations
- User statistics
- Data persistence

## 📈 Performance Features

### Automatic Cleanup
- Removes old interaction data (configurable retention period)
- Prevents JSON file from growing indefinitely
- Maintains system performance

### Caching
- Frontend caches recommendations for 2 minutes
- Allows for frequent updates while maintaining responsiveness

### Fallback System
- If AI system fails, falls back to original recommendation engine
- Ensures system reliability

## 🔄 API Usage

### Get Recommendations
```typescript
const response = await fetch('/api/recommend', {
  method: 'POST',
  headers: { 'Content-Type': 'application/json' },
  body: JSON.stringify({
    user_id: 'user123',
    n: 8
  })
});
```

### Record Interaction
```typescript
const response = await fetch('/api/interaction', {
  method: 'POST',
  headers: { 'Content-Type': 'application/json' },
  body: JSON.stringify({
    user_id: 'user123',
    book_id: 'book456',
    type: 'view', // or 'rating', 'bookmark', etc.
    rating: 4 // optional
  })
});
```

### Get User Stats
```typescript
const response = await fetch('/api/user/stats/user123');
const userStats = await response.json();
```

## 🎯 Benefits

1. **Better User Experience**: New users discover hidden gems, returning users get personalized content
2. **Improved Discovery**: Helps lesser-known authors and books get visibility
3. **Data-Driven**: Recommendations improve over time as users interact
4. **Scalable**: JSON-based storage is simple and efficient for moderate user bases
5. **Intelligent**: Learns from user behavior patterns

## 🚧 Future Enhancements

- **Machine Learning Integration**: Could integrate with scikit-learn for more sophisticated algorithms
- **Real-time Updates**: WebSocket support for live preference updates
- **A/B Testing**: Compare recommendation strategies
- **Social Features**: Friend recommendations and reading groups
- **Content Analysis**: Analyze book descriptions and reviews for better matching

## 📝 Configuration

The system can be configured by modifying:
- `data/recommendation.json` - Data storage location
- Retention periods in `cleanup_old_data()`
- Scoring weights in `_calculate_book_score()`
- Recommendation counts in API calls

## 🔍 Monitoring

Check the recommendation system health by:
1. Monitoring `data/recommendation.json` file size
2. Reviewing user interaction counts
3. Testing recommendation quality with different user types
4. Monitoring API response times

---

*This AI recommendation system transforms the book discovery experience from a static list to a dynamic, learning system that grows smarter with every user interaction.* 