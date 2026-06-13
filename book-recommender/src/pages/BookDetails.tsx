import { useParams } from 'react-router-dom';
import { useQuery } from '@tanstack/react-query';
import { Container, Typography, Grid, Paper, Rating, Box, Button, Chip, Stack } from '@mui/material';

interface Book {
  id: string;
  title: string;
  authors: string;
  description: string;
  thumbnail_url?: string;
  average_rating?: number;
  categories?: string;
  preview_link?: string;
  info_link?: string;
  canonical_link?: string;
  web_reader_link?: string;
  buy_link?: string;
  epub_available?: boolean;
  pdf_available?: boolean;
  epub_link?: string;
  pdf_link?: string;
}

const fetchBookDetails = async (id: string): Promise<Book> => {
  const response = await fetch(`/api/books/${id}`);
  if (!response.ok) throw new Error('Failed to fetch book details');
  return response.json();
};

export default function BookDetails() {
  const { id } = useParams<{ id: string }>();
  const { data: book, isLoading, error } = useQuery<Book>(
    ['book', id],
    () => fetchBookDetails(id!),
    { enabled: !!id }
  );

  if (isLoading) return <Typography>Loading...</Typography>;
  if (error) return <Typography color="error">Error loading book details</Typography>;
  if (!book) return <Typography>Book not found</Typography>;

  return (
    <Container>
      <Paper sx={{ p: 3, mt: 3 }}>
        <Grid container spacing={3}>
          <Grid item xs={12} md={4}>
            <img
              src={book.thumbnail_url || `https://dummyimage.com/300x400/4B0082/ffffff&text=${encodeURIComponent(book.title || 'Book')}`}
              alt={book.title}
              style={{ width: '100%', maxWidth: '300px' }}
            />
            <Box sx={{ mt: 2 }}>
              <Stack direction="row" spacing={1} flexWrap="wrap" useFlexGap>
                {book.epub_available && (
                  <Chip color="primary" label="EPUB available" size="small" />
                )}
                {book.pdf_available && (
                  <Chip color="secondary" label="PDF available" size="small" />
                )}
              </Stack>
            </Box>
          </Grid>
          <Grid item xs={12} md={8}>
            <Typography variant="h4" gutterBottom>
              {book.title}
            </Typography>
            <Typography variant="h6" color="text.secondary" gutterBottom>
              {book.authors}
            </Typography>
            {book.average_rating && (
              <Box sx={{ display: 'flex', alignItems: 'center', mb: 2 }}>
                <Rating value={book.average_rating} precision={0.5} readOnly />
                <Typography variant="body2" sx={{ ml: 1 }}>
                  ({book.average_rating.toFixed(1)})
                </Typography>
              </Box>
            )}
            {book.categories && (
              <Typography variant="body2" color="text.secondary" gutterBottom>
                Categories: {book.categories}
              </Typography>
            )}
            <Typography variant="body1" paragraph>
              {book.description}
            </Typography>

            <Stack direction="row" spacing={2} sx={{ mt: 2, flexWrap: 'wrap' }}>
              {book.web_reader_link && (
                <Button variant="contained" color="primary" href={book.web_reader_link} target="_blank" rel="noopener">
                  Read Preview
                </Button>
              )}
              {book.epub_link && (
                <Button variant="outlined" color="primary" href={book.epub_link} target="_blank" rel="noopener">
                  Open EPUB
                </Button>
              )}
              {book.pdf_link && (
                <Button variant="outlined" color="secondary" href={book.pdf_link} target="_blank" rel="noopener">
                  Open PDF
                </Button>
              )}
              {book.buy_link && (
                <Button variant="outlined" color="inherit" href={book.buy_link} target="_blank" rel="noopener">
                  Buy
                </Button>
              )}
              {book.info_link && (
                <Button color="inherit" href={book.info_link} target="_blank" rel="noopener">
                  More Info
                </Button>
              )}
            </Stack>
          </Grid>
        </Grid>
      </Paper>
    </Container>
  );
} 