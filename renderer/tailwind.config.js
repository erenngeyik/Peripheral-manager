// Tailwind yapılandırması — koyu tema temelli periferik yönetim arayüzü.
/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{ts,tsx}'],
  theme: {
    extend: {
      colors: {
        // Synapse benzeri koyu palet
        base: '#0f1115',
        surface: '#181b22',
        accent: '#22d3ee',
      },
    },
  },
  plugins: [],
};
