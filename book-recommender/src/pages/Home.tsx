import { useEffect } from 'react';
import { useQuery } from '@tanstack/react-query';
import { motion } from 'framer-motion';
import { Card, CardContent, Typography, Button, Skeleton } from '@mui/material';
import { ChevronRight, NewReleases } from '@mui/icons-material';
import { useNavigate } from 'react-router-dom';
import { fetchNewBooks, fetchRecommendations } from '../api/books';
import BookCard from '../components/BookCard';
import { useAuth } from '../contexts/AuthContext';
import React from 'react';

const Home = () => {
  const { user } = useAuth();
  const navigate = useNavigate();

  console.log('Home component rendering...');

  const { data: newBooks, isLoading: isLoadingNew, error: newBooksError } = useQuery({
    queryKey: ['newBooks'],
    queryFn: fetchNewBooks,
    retry: 3,
    retryDelay: 1000,
    staleTime: 5 * 60 * 1000, // 5 minutes
  });

  console.log('Home component state:', {
    newBooks,
    isLoadingNew,
    newBooksError,
    newBooksLength: Array.isArray(newBooks) ? newBooks.length : 0
  });

  // Debug: Log first book data if available
  React.useEffect(() => {
    if (Array.isArray(newBooks) && newBooks.length > 0) {
      console.log('First book data:', newBooks[0]);
      console.log('First book thumbnail_url:', newBooks[0].thumbnail_url);
    }
  }, [newBooks]);

  // Group books by genre
  const booksByGenre = React.useMemo(() => {
    if (!Array.isArray(newBooks)) return {};
    
    const grouped: Record<string, any[]> = {};
    newBooks.forEach(book => {
      const genre = book.genre || 'Other';
      if (!grouped[genre]) {
        grouped[genre] = [];
      }
      grouped[genre].push(book);
    });
    
    return grouped;
  }, [newBooks]);

  const { data: recommendations, isLoading: isLoadingRecs } = useQuery({
    queryKey: ['recommendations', user?.id],
    queryFn: () => fetchRecommendations(user?.id),
    enabled: !!user,
    staleTime: 2 * 60 * 1000, // 2 minutes - AI recommendations can change frequently
  });

  useEffect(() => {
    // Fetch featured books (e.g., bestsellers or trending)
    // This would be implemented in the API
  }, []);

  const containerVariants = {
    hidden: { opacity: 0 },
    visible: {
      opacity: 1,
      transition: {
        staggerChildren: 0.1
      }
    }
  };

  return (
    <div className="space-y-12">
      {/* Hero Section */}
      <motion.section
        initial={{ opacity: 0, y: 20 }}
        animate={{ opacity: 1, y: 0 }}
        className="text-center py-16"
      >
        <h1 className="text-4xl md:text-6xl font-bold mb-6 bg-gradient-to-r from-purple-400 to-pink-600 bg-clip-text text-transparent">
        A Smart Bridge To Your Next Great Read
        </h1>
        <p className="text-xl text-gray-300 mb-8 max-w-2xl mx-auto">
        Find faster. Read smarter. Enjoy more
        </p>
        <Button
          variant="contained"
          size="large"
          onClick={() => navigate('/search')}
          className="bg-gradient-to-r from-purple-500 to-pink-500 hover:from-purple-600 hover:to-pink-600"
        >
          Start Exploring
        </Button>
      </motion.section>

      {/* New Releases - Prominent Section */}
      <motion.section
        initial={{ opacity: 0, y: 20 }}
        animate={{ opacity: 1, y: 0 }}
        className="bg-gradient-to-r from-purple-900/20 to-pink-900/20 rounded-3xl p-8 border border-purple-500/20"
      >
        <div className="flex items-center justify-center mb-8">
          <NewReleases className="text-purple-400 text-3xl mr-3" />
          <h2 className="text-3xl font-bold text-white">Latest Books (2024-2025)</h2>
        </div>
        <p className="text-center text-gray-300 mb-8 text-lg">
          Discover the newest releases published in 2024 and 2025, organized by genre
        </p>
        
        {isLoadingNew ? (
          <motion.div
            variants={containerVariants}
            initial="hidden"
            animate="visible"
            className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 2xl:grid-cols-6 gap-4"
          >
            {Array(12).fill(0).map((_, i) => (
              <Card key={i} className="h-full bg-white/5 backdrop-blur-lg">
                <Skeleton variant="rectangular" height={200} />
                <CardContent>
                  <Skeleton variant="text" height={24} />
                  <Skeleton variant="text" height={20} />
                  <Skeleton variant="text" height={60} />
                </CardContent>
              </Card>
            ))}
          </motion.div>
        ) : newBooksError ? (
          <div className="text-center p-8">
            <Typography variant="h6" color="error" gutterBottom>
              Failed to load new books
            </Typography>
            <Typography variant="body2" color="text.secondary" gutterBottom>
              {newBooksError.message}
            </Typography>
            <Button 
              variant="outlined" 
              color="primary" 
              onClick={() => window.location.reload()}
              sx={{ mt: 2 }}
            >
              Try Again
            </Button>
          </div>
        ) : Object.keys(booksByGenre).length > 0 ? (
          <div className="space-y-12">
            {Object.entries(booksByGenre).map(([genre, books]) => (
              <div key={genre} className="space-y-4">
                <div className="flex items-center justify-between">
                  <Typography variant="h5" className="text-white font-semibold">
                    {genre}
                  </Typography>
                  <Button
                    variant="text"
                    color="primary"
                    onClick={() => navigate(`/search?q=${encodeURIComponent(genre)}`)}
                    endIcon={<ChevronRight />}
                  >
                    View All {genre}
                  </Button>
                </div>
                <motion.div
                  variants={containerVariants}
                  initial="hidden"
                  animate="visible"
                  className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 2xl:grid-cols-6 gap-4"
                >
                  {books.map((book: any) => (
                    <BookCard key={book.id} book={book} />
                  ))}
                </motion.div>
              </div>
            ))}
          </div>
        ) : (
          <div className="text-center p-8">
            <Typography variant="h6" color="text.secondary" gutterBottom>
              No new books found
            </Typography>
            <Typography variant="body2" color="text.secondary">
              Please try again later
            </Typography>
          </div>
        )}
        
        {Object.keys(booksByGenre).length > 0 && (
          <div className="text-center mt-8">
            <Button
              variant="outlined"
              color="primary"
              onClick={() => navigate('/search?q=new+releases')}
              endIcon={<ChevronRight />}
            >
              View All New Releases
            </Button>
          </div>
        )}
        
        {/* AI Recommendation System Info */}
        <div className="text-center mt-6 p-4 bg-gradient-to-r from-purple-900/30 to-pink-900/30 rounded-xl border border-purple-500/20">
          <Typography variant="body2" className="text-gray-300">
            🚀 <strong>New AI Recommendation System:</strong> New users discover hidden gems from new authors, 
            while returning users get personalized recommendations based on their reading preferences and interactions.
          </Typography>
        </div>
      </motion.section>

      {/* Featured Books */}
      <section>
        <div className="flex justify-between items-center mb-6">
          <h2 className="text-2xl font-semibold">Featured Books</h2>
          <Button
            endIcon={<ChevronRight />}
            onClick={() => navigate('/featured')}
          >
            View All
          </Button>
        </div>
        <motion.div
          variants={containerVariants}
          initial="hidden"
          animate="visible"
          className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 2xl:grid-cols-6 gap-4"
        >
          {/* featuredBooks.map((book: any) => (
            <BookCard key={book.id} book={book} />
          )) */}
        </motion.div>
      </section>

      {/* AI-Powered Personalized Recommendations */}
      {user && (
        <section>
          <div className="flex justify-between items-center mb-6">
            <h2 className="text-2xl font-semibold">🤖 AI Recommendations</h2>
            <Button
              endIcon={<ChevronRight />}
              onClick={() => navigate('/recommendations')}
            >
              View All
            </Button>
          </div>
          <motion.div
            variants={containerVariants}
            initial="hidden"
            animate="visible"
            className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 2xl:grid-cols-6 gap-4"
          >
            {isLoadingRecs ? (
              Array(4).fill(0).map((_, i) => (
                <Card key={i} className="h-full">
                  <Skeleton variant="rectangular" height={200} />
                  <CardContent>
                    <Skeleton variant="text" height={24} />
                    <Skeleton variant="text" height={20} />
                    <Skeleton variant="text" height={60} />
                  </CardContent>
                </Card>
              ))
            ) : Array.isArray(recommendations) && recommendations.length > 0 ? (
              recommendations.map((book: any) => (
                <BookCard key={book.id} book={book} />
              ))
            ) : (
              <div className="col-span-full text-center p-8">
                <Typography variant="h6" color="text.secondary" gutterBottom>
                  No recommendations available
                </Typography>
                <Typography variant="body2" color="text.secondary">
                  Start rating books to get personalized recommendations
                </Typography>
              </div>
            )}
          </motion.div>
        </section>
      )}

      {/* Reading Stats */}
      {user && (
        <section className="bg-gradient-to-r from-purple-900/50 to-pink-900/50 rounded-2xl p-8">
          <h2 className="text-2xl font-semibold mb-6">Your Reading Journey</h2>
          <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
            <Card className="bg-white/5 backdrop-blur-lg">
              <CardContent>
                <Typography variant="h6" className="text-purple-400">Books Read</Typography>
                <Typography variant="h3" className="my-2">24</Typography>
                <Typography variant="body2" color="text.secondary">
                  This year
                </Typography>
              </CardContent>
            </Card>
            <Card className="bg-white/5 backdrop-blur-lg">
              <CardContent>
                <Typography variant="h6" className="text-purple-400">Reading Goal</Typography>
                <Typography variant="h3" className="my-2">75%</Typography>
                <Typography variant="body2" color="text.secondary">
                  Of your yearly target
                </Typography>
              </CardContent>
            </Card>
            <Card className="bg-white/5 backdrop-blur-lg">
              <CardContent>
                <Typography variant="h6" className="text-purple-400">Current Streak</Typography>
                <Typography variant="h3" className="my-2">7 days</Typography>
                <Typography variant="body2" color="text.secondary">
                  Keep it up!
                </Typography>
              </CardContent>
            </Card>
          </div>
        </section>
      )}
    </div>
  );
};

export default Home; 