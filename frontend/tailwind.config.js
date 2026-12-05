/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,ts,jsx,tsx}'],
  theme: {
    extend: {
      colors: {
        brand: {
          primary: '#2563EB',
          primaryHover: '#1D4ED8',
          navy: '#0F172A',
          bg: '#F8FAFC',
          surface: '#FFFFFF',
          secondary: '#64748B',
          success: '#059669',
          warning: '#F59E0B',
          border: '#E2E8F0',
        },
      },
      fontFamily: {
        sans: ['Inter', 'system-ui', '-apple-system', 'sans-serif'],
      },
    },
  },
  plugins: [],
}
