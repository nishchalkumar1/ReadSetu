import { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import {
  Card,
  CardContent,
  Typography,
  Rating,
  IconButton,
  Box,
  Chip,
  Tooltip,
  Fade,
  CardActionArea,
  useTheme,
} from '@mui/material';
import {
  Bookmark as BookmarkIcon,
  BookmarkBorder as BookmarkBorderIcon,
  Share as ShareIcon,
} from '@mui/icons-material';
import { styled } from '@mui/material/styles';
import { recordBookInteraction } from '../api/books';
import { useAuth } from '../contexts/AuthContext';

interface Book {
  id: string;
  title: string;
  authors: string;
  description: string;
  thumbnail_url?: string;
  average_rating?: number;
  ratings_count?: number;
  categories?: string;
  recommendation_score?: number;
  recommendation_type?: string;
  user_matching_percentage?: number;
  published_date?: string;
}

interface BookCardProps {
  book: Book;
  onBookmark?: (bookId: string) => void;
  isBookmarked?: boolean;
}

const StyledCard = styled(Card)(({ theme }) => ({
  height: '100%',
  display: 'flex',
  flexDirection: 'column',
  position: 'relative',
  overflow: 'visible',
  '&::after': {
    content: '""',
    position: 'absolute',
    top: 0,
    left: 0,
    right: 0,
    bottom: 0,
    borderRadius: theme.shape.borderRadius,
    background: 'linear-gradient(45deg, rgba(138, 43, 226, 0.1), rgba(255, 107, 107, 0.1))',
    opacity: 0,
    transition: 'opacity 0.3s ease',
  },
  '&:hover': {
    '&::after': {
      opacity: 1,
    },
    '& .book-actions': {
      opacity: 1,
      transform: 'translateY(0)',
    },
  },
}));

const StyledCardMedia = styled('img')(() => ({
  width: '100%',
  height: 280,
  objectFit: 'cover',
  transition: 'none',
  position: 'relative',
}));

const BookActions = styled(Box)(({ theme }) => ({
  position: 'absolute',
  top: theme.spacing(1),
  right: theme.spacing(1),
  display: 'flex',
  gap: theme.spacing(1),
  opacity: 0,
  transform: 'translateY(-10px)',
  transition: 'all 0.3s ease',
  zIndex: 1,
}));

const StyledChip = styled(Chip)(({ theme }) => ({
  position: 'absolute',
  top: theme.spacing(1),
  left: theme.spacing(1),
  background: 'rgba(0, 0, 0, 0.7)',
  backdropFilter: 'blur(4px)',
  color: theme.palette.common.white,
  '& .MuiChip-label': {
    fontWeight: 500,
  },
}));

export default function BookCard({ book, onBookmark, isBookmarked = false }: BookCardProps) {
  const navigate = useNavigate();
  const [isHovered, setIsHovered] = useState(false);
  const theme = useTheme();
  const { user } = useAuth();

  // Track book view interaction
  useEffect(() => {
    if (user?.id && book.id) {
      recordBookInteraction(user.id, book.id, 'view').catch(error => {
        console.error('Failed to record book view interaction:', error);
      });
    }
  }, [user?.id, book.id]);

  const formatPublicationDate = (dateString: string) => {
    try {
      const year = dateString.substring(0, 4);
      const month = dateString.substring(5, 7);
      const monthNames = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun',
        'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
      const monthName = monthNames[parseInt(month) - 1] || '';
      return `${monthName} ${year}`;
    } catch (e) {
      return dateString.substring(0, 4);
    }
  };

  const isRecentBook = (dateString: string) => {
    try {
      const year = parseInt(dateString.substring(0, 4));
      const currentYear = new Date().getFullYear();
      return year >= currentYear - 2;
    } catch (e) {
      return false;
    }
  };

  const handleShare = async () => {
    if (navigator.share) {
      try {
        await navigator.share({
          title: book.title,
          text: `Check out "${book.title}" by ${book.authors}`,
          url: window.location.origin + `/book/${book.id}`,
        });
      } catch (error) {
        console.error('Error sharing:', error);
      }
    }
  };

  const handleBookmark = (e: React.MouseEvent) => {
    e.stopPropagation();
    if (onBookmark) {
      onBookmark(book.id);
    }
  };

  return (
    <StyledCard
      onMouseEnter={() => setIsHovered(true)}
      onMouseLeave={() => setIsHovered(false)}
    >
      <CardActionArea onClick={() => navigate(`/book/${book.id}`)}>
        <Box sx={{ position: 'relative' }}>
          <StyledCardMedia
            src={book.thumbnail_url || `https://dummyimage.com/300x400/4B0082/ffffff&text=${encodeURIComponent(book.title || 'Book')}`}
            alt={book.title}
            onError={(e: React.SyntheticEvent<HTMLImageElement>) => {
              console.error(`Failed to load image for book "${book.title}":`, book.thumbnail_url);
              e.currentTarget.onerror = null;
              e.currentTarget.src = `https://dummyimage.com/300x400/4B0082/ffffff&text=${encodeURIComponent(book.title || 'Book')}`;
            }}
            onLoad={() => {
              console.log(`Successfully loaded image for book "${book.title}":`, book.thumbnail_url);
            }}
          />

          <BookActions className="book-actions">
            <Tooltip title={isBookmarked ? "Remove from bookmarks" : "Add to bookmarks"}>
              <IconButton
                size="small"
                onClick={handleBookmark}
                sx={{
                  bgcolor: 'rgba(0, 0, 0, 0.7)',
                  backdropFilter: 'blur(4px)',
                  '&:hover': { bgcolor: 'rgba(0, 0, 0, 0.8)' },
                }}
              >
                {isBookmarked ? <BookmarkIcon color="primary" /> : <BookmarkBorderIcon />}
              </IconButton>
            </Tooltip>
            <Tooltip title="Share">
              <IconButton
                size="small"
                onClick={handleShare}
                sx={{
                  bgcolor: 'rgba(0, 0, 0, 0.7)',
                  backdropFilter: 'blur(4px)',
                  '&:hover': { bgcolor: 'rgba(0, 0, 0, 0.8)' },
                }}
              >
                <ShareIcon />
              </IconButton>
            </Tooltip>
          </BookActions>

          {book.recommendation_type && (
            <StyledChip
              label={book.recommendation_type === 'hybrid' ? 'Recommended for you' :
                book.recommendation_type === 'content_based' ? 'Similar books' :
                  'Popular'}
              size="small"
            />
          )}

          {book.published_date && (
            <Box
              sx={{
                position: 'absolute',
                top: theme.spacing(1),
                left: theme.spacing(1),
                background: isRecentBook(book.published_date)
                  ? 'linear-gradient(45deg, #FF6B6B, #FF8E8E)'
                  : 'rgba(0, 0, 0, 0.8)',
                color: 'white',
                padding: '6px 12px',
                borderRadius: '15px',
                fontSize: '0.8rem',
                fontWeight: 600,
                zIndex: 2,
                backdropFilter: 'blur(4px)',
                boxShadow: isRecentBook(book.published_date)
                  ? '0 2px 8px rgba(255, 107, 107, 0.4)'
                  : 'none',
              }}
            >
              {isRecentBook(book.published_date) ? '🆕 ' : ''}
              {formatPublicationDate(book.published_date)}
            </Box>
          )}

          {book.user_matching_percentage && (
            <Box
              sx={{
                position: 'absolute',
                top: theme.spacing(1),
                right: theme.spacing(1),
                background: 'linear-gradient(45deg, #8A2BE2, #FF6B6B)',
                color: 'white',
                borderRadius: '20px',
                padding: '4px 12px',
                fontSize: '0.875rem',
                fontWeight: 600,
                zIndex: 2,
                boxShadow: '0 2px 8px rgba(0, 0, 0, 0.3)',
              }}
            >
              {book.user_matching_percentage}% Match
            </Box>
          )}
        </Box>

        <CardContent sx={{ flexGrow: 1, display: 'flex', flexDirection: 'column', gap: 0.5, p: 1.5 }}>
          <Typography
            variant="h6"
            component="h2"
            sx={{
              fontWeight: 600,
              display: '-webkit-box',
              WebkitLineClamp: 2,
              WebkitBoxOrient: 'vertical',
              overflow: 'hidden',
              lineHeight: 1.3,
              fontSize: '1rem',
            }}
          >
            {book.title}
          </Typography>

          <Typography
            variant="body2"
            color="text.secondary"
            sx={{
              display: '-webkit-box',
              WebkitLineClamp: 1,
              WebkitBoxOrient: 'vertical',
              overflow: 'hidden',
              fontSize: '0.8rem',
            }}
          >
            {book.authors}
          </Typography>

          {book.average_rating && (
            <Box sx={{ display: 'flex', alignItems: 'center', gap: 1, mb: 0.5 }}>
              <Rating
                value={book.average_rating}
                precision={0.5}
                size="small"
                readOnly
                sx={{
                  '& .MuiRating-iconFilled': {
                    color: '#FFD700',
                  },
                  '& .MuiRating-iconHover': {
                    color: '#FFD700',
                  },
                }}
              />
              <Typography
                variant="body2"
                color="text.secondary"
                sx={{ fontWeight: 500, fontSize: '0.75rem' }}
              >
                {book.average_rating.toFixed(1)} ({book.ratings_count || 0} reviews)
                {book.average_rating > 0 && (book.ratings_count || 0) < 50 && (
                  <span style={{ color: '#FFA500', fontWeight: 'bold', marginLeft: '4px' }}>~</span>
                )}
              </Typography>
            </Box>
          )}

          <Typography
            variant="body2"
            color="text.secondary"
            sx={{
              display: '-webkit-box',
              WebkitLineClamp: 2,
              WebkitBoxOrient: 'vertical',
              overflow: 'hidden',
              mt: 0.5,
              fontSize: '0.8rem',
            }}
          >
            {book.description}
          </Typography>

          {book.recommendation_score && (
            <Fade in={isHovered}>
              <Typography
                variant="caption"
                sx={{
                  position: 'absolute',
                  bottom: 8,
                  right: 8,
                  color: 'primary.main',
                  fontWeight: 500,
                }}
              >
                {Math.round(book.recommendation_score * 100)}% match
              </Typography>
            </Fade>
          )}
        </CardContent>
      </CardActionArea>
    </StyledCard>
  );
}
