import { useState, useEffect } from 'react';
import { useAuth } from '../contexts/AuthContext';
import {
  Container,
  Paper,
  Typography,
  Button,
  Box,
  Avatar,
  Divider,
  Chip,
  Grid,
  Card,
  CardContent,
  FormControl,
  InputLabel,
  Select,
  MenuItem,
  TextField,
  IconButton,
  Alert,
  CircularProgress,
  Tabs,
  Tab,
} from '@mui/material';
import type { SelectChangeEvent } from '@mui/material/Select';
import {
  Edit as EditIcon,
  Save as SaveIcon,
  Cancel as CancelIcon,
  Favorite as FavoriteIcon,
  History as HistoryIcon,
  Settings as SettingsIcon,
  Bookmark as BookmarkIcon,
} from '@mui/icons-material';
import BookCard from '../components/BookCard';

interface TabPanelProps {
  children?: React.ReactNode;
  index: number;
  value: number;
}

function TabPanel(props: TabPanelProps) {
  const { children, value, index, ...other } = props;

  return (
    <div
      role="tabpanel"
      hidden={value !== index}
      id={`profile-tabpanel-${index}`}
      aria-labelledby={`profile-tab-${index}`}
      {...other}
    >
      {value === index && <Box sx={{ py: 3 }}>{children}</Box>}
    </div>
  );
}

const genres = [
  'Fiction', 'Science Fiction', 'Fantasy', 'Mystery', 'Thriller',
  'Romance', 'Historical Fiction', 'Non-Fiction', 'Biography',
  'Self-Help', 'Business', 'Cooking', 'Travel', 'Philosophy',
  'Psychology', 'Poetry', 'Drama', 'Horror', 'Adventure'
];

const Profile = () => {
  const { user, logout, updateProfile } = useAuth();
  const [tabValue, setTabValue] = useState(0);
  const [isEditing, setIsEditing] = useState(false);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [success, setSuccess] = useState('');
  
  const [profileData, setProfileData] = useState({
    fullName: user?.fullName || '',
    email: user?.email || '',
    preferences: {
      genres: user?.preferences?.genres || [],
      favoriteAuthors: user?.preferences?.favoriteAuthors || [],
    },
  });
  
  const [authorInput, setAuthorInput] = useState('');
  const [readingHistory, setReadingHistory] = useState<any[]>([]);
  const [favoriteBooks, setFavoriteBooks] = useState<any[]>([]);

  useEffect(() => {
    // Load user data
    if (user) {
      setProfileData({
        fullName: user.fullName || '',
        email: user.email || '',
        preferences: {
          genres: user.preferences?.genres || [],
          favoriteAuthors: user.preferences?.favoriteAuthors || [],
        },
      });
    }
    
    // Load reading history and favorites (mock data for now)
    loadUserData();
  }, [user]);

  const loadUserData = async () => {
    // In a real app, this would fetch from your API
    setReadingHistory([
      // Mock reading history
    ]);
    setFavoriteBooks([
      // Mock favorite books
    ]);
  };

  const handleTabChange = (event: React.SyntheticEvent, newValue: number) => {
    setTabValue(newValue);
  };

  const handleChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    setProfileData({
      ...profileData,
      [e.target.name]: e.target.value,
    });
  };

  const handleGenreChange = (event: SelectChangeEvent<string[]>) => {
    const value = event.target.value;
    setProfileData({
      ...profileData,
      preferences: {
        ...profileData.preferences,
        genres: typeof value === 'string' ? value.split(',') : value,
      },
    });
  };

  const handleAuthorInput = (e: React.KeyboardEvent<HTMLInputElement>) => {
    if (e.key === 'Enter' && authorInput.trim()) {
      e.preventDefault();
      if (!profileData.preferences.favoriteAuthors.includes(authorInput.trim())) {
        setProfileData({
          ...profileData,
          preferences: {
            ...profileData.preferences,
            favoriteAuthors: [...profileData.preferences.favoriteAuthors, authorInput.trim()],
          },
        });
        setAuthorInput('');
      }
    }
  };

  const removeAuthor = (authorToRemove: string) => {
    setProfileData({
      ...profileData,
      preferences: {
        ...profileData.preferences,
        favoriteAuthors: profileData.preferences.favoriteAuthors.filter(author => author !== authorToRemove),
      },
    });
  };

  const handleSave = async () => {
    setLoading(true);
    setError('');
    setSuccess('');

    try {
      await updateProfile(profileData);
      setSuccess('Profile updated successfully!');
      setIsEditing(false);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to update profile');
    } finally {
      setLoading(false);
    }
  };

  const handleCancel = () => {
    setProfileData({
      fullName: user?.fullName || '',
      email: user?.email || '',
      preferences: {
        genres: user?.preferences?.genres || [],
        favoriteAuthors: user?.preferences?.favoriteAuthors || [],
      },
    });
    setIsEditing(false);
    setError('');
  };

  if (!user) {
    return (
      <Container maxWidth="md">
        <Box sx={{ py: 4, textAlign: 'center' }}>
          <Typography variant="h5" color="text.secondary">
            Please log in to view your profile
          </Typography>
        </Box>
      </Container>
    );
  }

  return (
    <Container maxWidth="lg">
      <Box sx={{ py: 4 }}>
        {/* Profile Header */}
        <Paper
          elevation={8}
          sx={{
            p: 4,
            mb: 4,
            background: 'rgba(255, 255, 255, 0.05)',
            backdropFilter: 'blur(20px)',
            border: '1px solid rgba(255, 255, 255, 0.1)',
            borderRadius: 3,
          }}
        >
          <Box sx={{ display: 'flex', alignItems: 'center', mb: 3 }}>
            <Avatar
              sx={{
                width: 80,
                height: 80,
                mr: 3,
                background: 'linear-gradient(45deg, #8A2BE2, #FF6B6B)',
                fontSize: '2rem',
              }}
            >
              {user.fullName?.[0]?.toUpperCase() || user.email?.[0]?.toUpperCase()}
            </Avatar>
            <Box sx={{ flexGrow: 1 }}>
              <Typography variant="h4" component="h1" sx={{ mb: 1 }}>
                {user.fullName || 'User'}
              </Typography>
              <Typography variant="body1" color="text.secondary">
                {user.email}
              </Typography>
            </Box>
            <Box>
              {!isEditing ? (
                <Button
                  variant="outlined"
                  startIcon={<EditIcon />}
                  onClick={() => setIsEditing(true)}
                  sx={{ mr: 2 }}
                >
                  Edit Profile
                </Button>
              ) : (
                <>
                  <Button
                    variant="contained"
                    startIcon={loading ? <CircularProgress size={20} /> : <SaveIcon />}
                    onClick={handleSave}
                    disabled={loading}
                    sx={{ mr: 2 }}
                  >
                    Save
                  </Button>
                  <Button
                    variant="outlined"
                    startIcon={<CancelIcon />}
                    onClick={handleCancel}
                    disabled={loading}
                  >
                    Cancel
                  </Button>
                </>
              )}
            </Box>
          </Box>

          {error && (
            <Alert severity="error" sx={{ mb: 2 }}>
              {error}
            </Alert>
          )}

          {success && (
            <Alert severity="success" sx={{ mb: 2 }}>
              {success}
            </Alert>
          )}

          {/* Profile Tabs */}
          <Box sx={{ borderBottom: 1, borderColor: 'divider' }}>
            <Tabs value={tabValue} onChange={handleTabChange}>
              <Tab label="Profile" icon={<SettingsIcon />} iconPosition="start" />
              <Tab label="Reading History" icon={<HistoryIcon />} iconPosition="start" />
              <Tab label="Favorites" icon={<FavoriteIcon />} iconPosition="start" />
            </Tabs>
          </Box>

          {/* Profile Tab */}
          <TabPanel value={tabValue} index={0}>
            <Grid container spacing={3}>
              <Grid item xs={12} md={6}>
                <Typography variant="h6" sx={{ mb: 2 }}>
                  Personal Information
                </Typography>
                <TextField
                  fullWidth
                  label="Full Name"
                  name="fullName"
                  value={profileData.fullName}
                  onChange={handleChange}
                  disabled={!isEditing}
                  sx={{ mb: 2 }}
                />
                <TextField
                  fullWidth
                  label="Email"
                  name="email"
                  value={profileData.email}
                  disabled
                  sx={{ mb: 2 }}
                />
              </Grid>

              <Grid item xs={12} md={6}>
                <Typography variant="h6" sx={{ mb: 2 }}>
                  Reading Preferences
                </Typography>
                
                <FormControl fullWidth sx={{ mb: 2 }}>
                  <InputLabel>Preferred Genres</InputLabel>
                  <Select
                    multiple
                    value={profileData.preferences.genres}
                    onChange={handleGenreChange}
                    disabled={!isEditing}
                    renderValue={(selected) => (
                      <Box sx={{ display: 'flex', flexWrap: 'wrap', gap: 0.5 }}>
                        {selected.map((value) => (
                          <Chip key={value} label={value} size="small" />
                        ))}
                      </Box>
                    )}
                  >
                    {genres.map((genre) => (
                      <MenuItem key={genre} value={genre}>
                        {genre}
                      </MenuItem>
                    ))}
                  </Select>
                </FormControl>

                <TextField
                  fullWidth
                  label="Favorite Authors"
                  value={authorInput}
                  onChange={(e) => setAuthorInput(e.target.value)}
                  onKeyPress={handleAuthorInput}
                  disabled={!isEditing}
                  placeholder={isEditing ? "Press Enter to add author" : ""}
                  sx={{ mb: 2 }}
                />

                {profileData.preferences.favoriteAuthors.length > 0 && (
                  <Box sx={{ display: 'flex', flexWrap: 'wrap', gap: 1 }}>
                    {profileData.preferences.favoriteAuthors.map((author) => (
                      <Chip
                        key={author}
                        label={author}
                        onDelete={isEditing ? () => removeAuthor(author) : undefined}
                        color="primary"
                        variant="outlined"
                      />
                    ))}
                  </Box>
                )}
              </Grid>
            </Grid>
          </TabPanel>

          {/* Reading History Tab */}
          <TabPanel value={tabValue} index={1}>
            <Typography variant="h6" sx={{ mb: 2 }}>
              Recently Viewed Books
            </Typography>
            {readingHistory.length > 0 ? (
              <Grid container spacing={2}>
                {readingHistory.map((book) => (
                  <Grid item xs={12} sm={6} md={4} lg={3} key={book.id}>
                    <BookCard book={book} />
                  </Grid>
                ))}
              </Grid>
            ) : (
              <Box sx={{ textAlign: 'center', py: 4 }}>
                <Typography color="text.secondary">
                  No reading history yet. Start exploring books!
                </Typography>
              </Box>
            )}
          </TabPanel>

          {/* Favorites Tab */}
          <TabPanel value={tabValue} index={2}>
            <Typography variant="h6" sx={{ mb: 2 }}>
              Your Favorite Books
            </Typography>
            {favoriteBooks.length > 0 ? (
              <Grid container spacing={2}>
                {favoriteBooks.map((book) => (
                  <Grid item xs={12} sm={6} md={4} lg={3} key={book.id}>
                    <BookCard book={book} />
                  </Grid>
                ))}
              </Grid>
            ) : (
              <Box sx={{ textAlign: 'center', py: 4 }}>
                <Typography color="text.secondary">
                  No favorite books yet. Start bookmarking books you love!
                </Typography>
              </Box>
            )}
          </TabPanel>
        </Paper>
      </Box>
    </Container>
  );
};

export default Profile; 