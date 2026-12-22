/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{ts,tsx}'],
  theme: {
    extend: {
      fontFamily: {
        serif: ['"Cormorant Garamond"', 'Georgia', 'Cambria', 'serif'],
        sans: ['"Plus Jakarta Sans"', 'system-ui', '-apple-system', 'sans-serif'],
      },
      colors: {
        ivory: '#F1EBDD',
        paper: '#FAF7F0',
        forest: {
          DEFAULT: '#263C32',
          light: '#334E42',
          dark: '#1B2B24',
        },
        terracotta: {
          DEFAULT: '#B96F48',
          light: '#C98560',
          dark: '#9C5936',
        },
        stone: {
          DEFAULT: '#A6A18C',
          light: '#C9C4B2',
          muted: '#7E7966',
        },
        slateink: {
          DEFAULT: '#303B40',
          light: '#526066',
        },
      },
      boxShadow: {
        editorial: '0 18px 42px -28px rgba(38, 60, 50, 0.28)',
      },
    },
  },
  plugins: [],
};
