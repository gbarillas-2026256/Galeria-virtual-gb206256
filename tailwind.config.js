/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,jsx}'],
  theme: {
    extend: {
      colors: {
        nerv: '#EF4036',
        carbon: '#0B0B0D',
        panel: '#141417',
        silver: '#B8BCC4',
        eva: { purple: '#7B3FE4', green: '#9EF01A' },
      },
      fontFamily: {
        rex: ['Orbitron', 'sans-serif'], // títulos grandes (.title-rex); sin fuente propia por ahora
        tech: ['Orbitron', 'sans-serif'],
        mono: ['"Share Tech Mono"', 'ui-monospace', 'monospace'],
      },
      keyframes: {
        blink: { '0%,100%': { opacity: 1 }, '50%': { opacity: 0.2 } },
        sweep: { '0%': { transform: 'translateY(-100%)' }, '100%': { transform: 'translateY(100%)' } },
      },
      animation: { blink: 'blink 1.2s steps(2) infinite', sweep: 'sweep 4s linear infinite' },
    },
  },
  plugins: [],
}
