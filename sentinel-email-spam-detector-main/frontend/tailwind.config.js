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
        cyber: {
          bg: '#0b0f19',
          card: '#111827',
          cardElevated: '#151e33',
          cardHover: '#1a2642',
          border: 'rgba(255, 255, 255, 0.08)',
          borderAccent: 'rgba(99, 102, 241, 0.35)',
          indigo: '#6366f1',
          indigoHover: '#4f46e5',
          indigoLight: '#818cf8',
          cyan: '#06b6d4',
          threat: '#f43f5e',
          threatDark: '#881337',
          threatBg: 'rgba(244, 63, 94, 0.12)',
          safe: '#10b981',
          safeDark: '#064e3b',
          safeBg: 'rgba(16, 185, 129, 0.12)',
          textPrimary: '#f8fafc',
          textSecondary: '#94a3b8',
          textMuted: '#64748b',
        }
      },
      fontFamily: {
        sans: [
          '-apple-system',
          'BlinkMacSystemFont',
          '"Segoe UI"',
          'Roboto',
          'Inter',
          'system-ui',
          'sans-serif',
        ],
        mono: [
          'ui-monospace',
          'SFMono-Regular',
          'Menlo',
          'Monaco',
          'Consolas',
          'monospace',
        ],
      },
    },
  },
  plugins: [],
}
