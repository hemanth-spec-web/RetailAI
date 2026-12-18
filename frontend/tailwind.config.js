/** @type {import('tailwindcss').Config} */
export default {
  content: [
    "./index.html",
    "./src/**/*.{js,ts,jsx,tsx}",
  ],
  darkMode: 'class',
  theme: {
    extend: {
      colors: {
        brand: {
          50: '#f0fdf4',
          100: '#dcfce7',
          500: '#10b981',
          600: '#059669',
          700: '#047857',
          900: '#064e3b',
        },
        retail: {
          navy: '#0f172a',
          dark: '#0b0f19',
          card: '#131b2e',
          border: '#1e293b'
        }
      }
    },
  },
  plugins: [],
}
