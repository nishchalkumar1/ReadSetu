import { useState } from 'react';
import { useSearchParams } from 'react-router-dom';
import { useQuery } from '@tanstack/react-query';
import { Grid, TextField, Typography } from '@mui/material';
import BookCard from '../components/BookCard';
import { useAuth } from '../contexts/AuthContext';

interface Book {
  id: string;
  title: string;
  authors: string;
  description: string;
  thumbnail_url?: string;
  average_rating?: number;
  ratings_count?: number;
  user_matching_percentage?: number;
  published_date?: string;
}

const searchBooks = async (query: string, userId?: string): Promise<{ books: Book[] }> => {
  const params = new URLSearchParams({ q: query });
  if (userId) {
    params.append('user_id', userId);
  }
  const response = await fetch(`/api/search?${params.toString()}`);
  if (!response.ok) throw new Error('Search failed');
  return response.json();
};

export default function Search() {
  const [searchParams] = useSearchParams();
  const query = searchParams.get('q') || '';
  const [searchQuery, setSearchQuery] = useState(query);
  const { user } = useAuth();

  const { data, isLoading, error } = useQuery({
    queryKey: ['search', query, user?.id],
    queryFn: () => searchBooks(query, user?.id),
    enabled: !!query
  });

  return (
    <div>
      <TextField
        fullWidth
        variant="outlined"
        placeholder="Search for books..."
        value={searchQuery}
        onChange={(e) => setSearchQuery(e.target.value)}
        sx={{ mb: 4 }}
      />
      
      {isLoading && <Typography>Loading...</Typography>}
      {error && <Typography color="error">Error searching books</Typography>}
      
      <Grid container spacing={3}>
        {data?.books?.map((book: Book) => (
          <Grid item xs={12} sm={6} md={4} lg={3} key={book.id}>
            <BookCard book={book} />
          </Grid>
        ))}
      </Grid>
    </div>
  );
} 