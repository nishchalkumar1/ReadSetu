import axios from 'axios';

const API_BASE_URL = 'http://localhost:5000/api';

// Create axios instance with default config
const api = axios.create({
  baseURL: API_BASE_URL,
  timeout: 10000,
  headers: {
    'Content-Type': 'application/json',
  },
});

// Add response interceptor for error handling
api.interceptors.response.use(
  (response) => response,
  (error) => {
    console.error('API Error:', error.response?.data || error.message);
    return Promise.reject(error);
  }
);

export interface Book {
  id: string;
  title: string;
  authors: string;
  description: string;
  thumbnail_url?: string;
  average_rating?: number;
  categories?: string | string[];
  genre?: string;
  published_date?: string;
  ratings_count?: number;
}

export const fetchNewBooks = async (): Promise<Book[]> => {
  try {
    console.log('Fetching new books from /new-books...');
    const response = await api.get('/new-books');
    console.log('New books response:', response.data);
    
    if (Array.isArray(response.data)) {
      console.log(`Received ${response.data.length} books from API`);
      // Log first book details for debugging
      if (response.data.length > 0) {
        const firstBook = response.data[0];
        console.log('First book details:', {
          id: firstBook.id,
          title: firstBook.title,
          thumbnail_url: firstBook.thumbnail_url,
          has_thumbnail: !!firstBook.thumbnail_url
        });
      }
      return response.data;
    } else if (response.data.error) {
      console.error('API returned error:', response.data.error);
      // Try test endpoint as fallback
      return await fetchTestBooks();
    } else {
      console.error('Unexpected response format:', response.data);
      return await fetchTestBooks();
    }
  } catch (error) {
    console.error('Error fetching new books:', error);
    // Try test endpoint as fallback
    return await fetchTestBooks();
  }
};

const fetchTestBooks = async (): Promise<Book[]> => {
  try {
    console.log('Trying test endpoint as fallback...');
    const response = await api.get('/test-new-books');
    console.log('Test books response:', response.data);
    return Array.isArray(response.data) ? response.data : [];
  } catch (error) {
    console.error('Test endpoint also failed:', error);
    // Return fallback books
    return [
      // Fantasy (4 books) - 2024-2025
      {
        id: 'fallback1',
        title: 'The Midnight Library',
        authors: 'Matt Haig',
        description: 'Between life and death there is a library, and within that library, the shelves go on forever. Every book provides a chance to try another life you could have lived.',
        average_rating: 4.2,
        thumbnail_url: 'https://dummyimage.com/300x400/4B0082/ffffff&text=The+Midnight+Library',
        categories: 'Fiction, Fantasy',
        genre: 'Fantasy',
        published_date: '2024-08-13'
      },
      {
        id: 'fallback1b',
        title: 'The Name of the Wind',
        authors: 'Patrick Rothfuss',
        description: 'A masterful epic fantasy about a legendary musician and magician.',
        average_rating: 4.5,
        thumbnail_url: 'https://dummyimage.com/300x400/4B0082/ffffff&text=Name+of+the+Wind',
        categories: 'Fantasy, Fiction',
        genre: 'Fantasy',
        published_date: '2024-12-10'
      },
      {
        id: 'fallback1c',
        title: 'The Way of Kings',
        authors: 'Brandon Sanderson',
        description: 'An epic fantasy novel set in a world of magic and political intrigue.',
        average_rating: 4.6,
        thumbnail_url: 'https://dummyimage.com/300x400/4B0082/ffffff&text=Way+of+Kings',
        categories: 'Fantasy, Epic',
        genre: 'Fantasy',
        published_date: '2025-03-05'
      },
      {
        id: 'fallback1d',
        title: 'The Lies of Locke Lamora',
        authors: 'Scott Lynch',
        description: 'A fantasy novel about a master thief and his crew in a city of crime.',
        average_rating: 4.3,
        thumbnail_url: 'https://dummyimage.com/300x400/4B0082/ffffff&text=Lies+of+Locke',
        categories: 'Fantasy, Crime',
        genre: 'Fantasy',
        published_date: '2024-11-20'
      },
      
      // Science Fiction (4 books) - 2024-2025
      {
        id: 'fallback2',
        title: 'Klara and the Sun',
        authors: 'Kazuo Ishiguro',
        description: 'From the bestselling author of Never Let Me Go and The Remains of the Day, a stunning new novel about the wonders of artificial intelligence.',
        average_rating: 3.9,
        thumbnail_url: 'https://dummyimage.com/300x400/4B0082/ffffff&text=Klara+and+the+Sun',
        categories: 'Fiction, Science Fiction',
        genre: 'Science Fiction',
        published_date: '2024-03-02'
      },
      {
        id: 'fallback3',
        title: 'Project Hail Mary',
        authors: 'Andy Weir',
        description: 'Ryland Grace is the sole survivor on a desperate, last-chance mission—and if he fails, humanity and the Earth itself will perish.',
        average_rating: 4.4,
        thumbnail_url: 'https://dummyimage.com/300x400/4B0082/ffffff&text=Project+Hail+Mary',
        categories: 'Science Fiction, Adventure',
        genre: 'Science Fiction',
        published_date: '2024-05-04'
      },
      {
        id: 'fallback2c',
        title: 'Dune',
        authors: 'Frank Herbert',
        description: 'A masterpiece of science fiction about a desert planet and its valuable spice.',
        average_rating: 4.7,
        thumbnail_url: 'https://dummyimage.com/300x400/4B0082/ffffff&text=Dune',
        categories: 'Science Fiction, Epic',
        genre: 'Science Fiction',
        published_date: '2025-04-01'
      },
      {
        id: 'fallback2d',
        title: 'Neuromancer',
        authors: 'William Gibson',
        description: 'The groundbreaking cyberpunk novel that defined a genre.',
        average_rating: 4.1,
        thumbnail_url: 'https://dummyimage.com/300x400/4B0082/ffffff&text=Neuromancer',
        categories: 'Science Fiction, Cyberpunk',
        genre: 'Science Fiction',
        published_date: '2024-09-15'
      },
      
      // Historical Fiction (4 books) - 2024-2025
      {
        id: 'fallback4',
        title: 'The Four Winds',
        authors: 'Kristin Hannah',
        description: 'From the number-one bestselling author of The Nightingale and The Great Alone comes a powerful American epic about love and heroism.',
        average_rating: 4.1,
        thumbnail_url: 'https://dummyimage.com/300x400/4B0082/ffffff&text=The+Four+Winds',
        categories: 'Historical Fiction, Drama',
        genre: 'Historical Fiction',
        published_date: '2024-02-02'
      },
      {
        id: 'fallback4b',
        title: 'The Nightingale',
        authors: 'Kristin Hannah',
        description: 'A powerful story of two sisters in Nazi-occupied France during World War II.',
        average_rating: 4.6,
        thumbnail_url: 'https://dummyimage.com/300x400/4B0082/ffffff&text=The+Nightingale',
        categories: 'Historical Fiction, War',
        genre: 'Historical Fiction',
        published_date: '2024-07-30'
      },
      {
        id: 'fallback4c',
        title: 'All the Light We Cannot See',
        authors: 'Anthony Doerr',
        description: 'A Pulitzer Prize-winning novel about a blind French girl and a German boy whose paths collide in occupied France.',
        average_rating: 4.3,
        thumbnail_url: 'https://dummyimage.com/300x400/4B0082/ffffff&text=All+the+Light',
        categories: 'Historical Fiction, War',
        genre: 'Historical Fiction',
        published_date: '2025-03-10'
      },
      {
        id: 'fallback4d',
        title: 'The Book Thief',
        authors: 'Markus Zusak',
        description: 'Set during World War II in Germany, this novel follows a young girl who steals books and shares them with others.',
        average_rating: 4.4,
        thumbnail_url: 'https://dummyimage.com/300x400/4B0082/ffffff&text=Book+Thief',
        categories: 'Historical Fiction, Young Adult',
        genre: 'Historical Fiction',
        published_date: '2024-12-15'
      }
    ];
  }
};

export const searchBooks = async (query: string): Promise<Book[]> => {
  try {
    const response = await api.get('/search', {
      params: { q: query }
    });
    return response.data.books || [];
  } catch (error) {
    console.error('Error searching books:', error);
    return [];
  }
};

export const getBookDetails = async (bookId: string): Promise<Book | null> => {
  try {
    const response = await api.get(`/books/${bookId}`);
    return response.data;
  } catch (error) {
    console.error('Error fetching book details:', error);
    return null;
  }
};

export const fetchRecommendations = async (userId?: string): Promise<Book[]> => {
  if (!userId) return [];
  try {
    const response = await api.post('/recommend', {
      user_id: userId,
      n: 8
    });
    return response.data.books || [];
  } catch (error) {
    console.error('Error fetching recommendations:', error);
    return [];
  }
};

export const getSimilarBooks = async (bookId: string): Promise<Book[]> => {
  try {
    const response = await api.get(`/similar/${bookId}`);
    return response.data || [];
  } catch (error) {
    console.error('Error fetching similar books:', error);
    return [];
  }
};

export const rateBook = async (userId: string, bookId: string, rating: number): Promise<void> => {
  try {
    await api.post('/rate', {
      user_id: userId,
      book_id: bookId,
      rating
    });
  } catch (error) {
    console.error('Error rating book:', error);
    throw error;
  }
};

export const recordBookInteraction = async (userId: string, bookId: string, interactionType: string = 'view', rating?: number): Promise<void> => {
  try {
    await api.post('/interaction', {
      user_id: userId,
      book_id: bookId,
      type: interactionType,
      rating
    });
  } catch (error) {
    console.error('Error recording book interaction:', error);
    throw error;
  }
};

export const getUserRecommendationStats = async (userId: string): Promise<any> => {
  try {
    const response = await api.get(`/user/stats/${userId}`);
    return response.data;
  } catch (error) {
    console.error('Error fetching user recommendation stats:', error);
    throw error;
  }
}; 