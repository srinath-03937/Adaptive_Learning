/** @type {import('tailwindcss').Config} */
export default {
  darkMode: 'class',
  content: ['./index.html', './src/**/*.{js,ts,jsx,tsx}'],
  theme: {
    extend: {
      colors: {
        brand: {
          50: '#eef2ff',
          100: '#e0e7ff',
          200: '#c7d2fe',
          500: '#7c6ee6',
          600: '#6554d9',
          700: '#5443c4',
          800: '#3f3199',
          900: '#312678',
        },
      },
      fontFamily: {
        sans: ['Inter', 'system-ui', '-apple-system', 'BlinkMacSystemFont', 'sans-serif'],
        display: ['Plus Jakarta Sans', 'Inter', 'system-ui', 'sans-serif'],
      },
      boxShadow: {
        soft: '0 4px 16px -4px rgba(32, 33, 43, 0.06), 0 1px 3px 0 rgba(32, 33, 43, 0.04)',
        elevated: '0 14px 32px -8px rgba(101, 84, 217, 0.16), 0 4px 12px -4px rgba(32, 33, 43, 0.06)',
        midnight: '0 12px 32px -8px rgba(2, 6, 23, 0.65), 0 1px 0 0 rgba(180, 195, 230, 0.08) inset',
      },
    },
  },
  plugins: [],
};
