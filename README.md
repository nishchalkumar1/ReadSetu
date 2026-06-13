# ReadSetu: Intelligent Hybrid Book Recommendation System

ReadSetu is a scalable hybrid recommendation framework that combines collaborative filtering, content-based filtering, and AI-driven semantic understanding to generate personalized book recommendations. The system integrates Google Books API for metadata retrieval and leverages NLP techniques such as TF-IDF vectorization and cosine similarity to model user preferences and book relevance.

## Key Features

* Hybrid recommendation architecture combining:

  * Collaborative Filtering
  * Content-Based Filtering
  * AI-Assisted Semantic Recommendations
* Personalized recommendation ranking based on user behavior and preferences
* TF-IDF and cosine similarity-based preference modeling
* User-book matching score generation (20–100%)
* Google Books API integration for large-scale book metadata retrieval
* Search and recommendation engine with contextual ranking
* User ratings and review system
* Detailed book information and recommendation explanations

## Recommendation Methodology

The recommendation score is computed using a weighted hybrid framework:

* Search Query Relevance (40%)

  * Title Matching
  * Author Matching
  * Genre Matching
  * Description Similarity

* User Preference Similarity (40%)

  * TF-IDF Vectorization
  * Cosine Similarity Scoring
  * Preference Profile Modeling

* Popularity & Quality Score (20%)

  * Average Rating
  * Review Count
  * Popularity Normalization

This approach enables personalized recommendations while balancing semantic relevance, user interests, and content quality.

## Technologies Used

### Machine Learning & NLP

* Scikit-Learn
* TF-IDF Vectorization
* Cosine Similarity
* Recommendation Systems
* NLP-based Preference Modeling

### Backend

* Python
* Flask
* MySQL
* OpenAI API
* Google Books API

### Frontend

* HTML5
* CSS3
* JavaScript
* Bootstrap 5

## Research Contribution

The recommendation framework was presented and published at:

**ICASS 2026 – International Conference on Intelligent Computing and Automation for Sustainable Solutions**

Paper:
**ReadSetu: A Scalable Genre-Aware Hybrid Recommendation Framework Integrating Textual Semantics and User Behavior Modeling**