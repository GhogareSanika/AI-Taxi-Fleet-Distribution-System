/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,jsx}'],
  theme: {
    extend: {
      colors: {
        navy: {
          50: '#f0f4fa',
          100: '#dce5f2',
          700: '#162447',
          800: '#0f1b36',
          900: '#0a1226',
          950: '#060b18',
        },
      },
    },
  },
  plugins: [],
}
