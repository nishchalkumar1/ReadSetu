/** @type {import('tailwindcss').Config} */
export default {
  content: [
    "./index.html",
    "./src/**/*.{js,ts,jsx,tsx}",
  ],
  theme: {
    extend: {
      colors: {
        primary: '#8A2BE2',
        secondary: '#FF6B6B',
        dark: {
          DEFAULT: '#0A0A0A',
          lighter: '#1A1A1A',
        }
      },
    },
  },
  plugins: [],
  // This is important to prevent conflicts with MUI
  corePlugins: {
    preflight: false,
  },
} 