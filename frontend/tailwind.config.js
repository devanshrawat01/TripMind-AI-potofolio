/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{ts,tsx}'],
  theme: {
    extend: {
      fontFamily: {
        sans: ['Inter', 'system-ui', '-apple-system', 'Segoe UI', 'sans-serif'],
      },
      colors: {
        ink: '#111827',
        mist: '#F6F7F9',
        brand: {
          50: '#EEF7F6',
          100: '#D4ECE8',
          500: '#0F766E',
          600: '#0D655E',
          700: '#0B534D',
        },
        amberwarn: '#B45309',
      },
      boxShadow: {
        card: '0 1px 2px rgba(17,24,39,0.04), 0 8px 24px -16px rgba(17,24,39,0.12)',
      },
    },
  },
  plugins: [],
};
