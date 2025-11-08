/** @type {import('tailwindcss').Config} */
module.exports = {
  content: [
    './pages/**/*.{js,ts,jsx,tsx,mdx}',
    './components/**/*.{js,ts,jsx,tsx,mdx}',
    './app/**/*.{js,ts,jsx,tsx,mdx}',
  ],
  theme: {
    extend: {
      colors: {
        'bg-primary': '#0a0e27',
        'bg-secondary': '#141829',
        'bg-tertiary': '#1e2139',
        'accent': '#00d9ff',
        'accent-secondary': '#ffd700',
        'text-primary': '#ffffff',
        'text-secondary': '#a0a0b0',
        'success': '#00ff88',
        'error': '#ff4466',
        'warning': '#ffaa00',
      },
      backgroundImage: {
        'gradient-primary': 'linear-gradient(135deg, #0a0e27 0%, #141829 100%)',
        'gradient-accent': 'linear-gradient(135deg, #00d9ff 0%, #ffd700 100%)',
        'gradient-success': 'linear-gradient(135deg, #00ff88 0%, #00d9ff 100%)',
        'gradient-text': 'linear-gradient(135deg, #00d9ff 0%, #ffd700 100%)',
      },
      fontFamily: {
        sans: ['Inter', '-apple-system', 'BlinkMacSystemFont', 'Segoe UI', 'Roboto', 'sans-serif'],
      },
      animation: {
        'spin-slow': 'spin 1s linear infinite',
      },
    },
  },
  plugins: [],
}

