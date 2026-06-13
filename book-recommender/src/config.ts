export const API_BASE_URL = 'http://localhost:5000/api';

export const API_ENDPOINTS = {
  NEW_BOOKS: '/new-books',
  SEARCH: '/search',
  BOOK_DETAILS: (id: string) => `/books/${id}`,
  RECOMMEND: '/recommend',
  RATE: '/rate',
  SIMILAR: (id: string) => `/similar/${id}`,
} as const; 