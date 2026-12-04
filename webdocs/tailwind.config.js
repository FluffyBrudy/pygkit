/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        obsidian: "#0b0f14",
        surface: "#121821",
        elevated: "#18202c",
        control: "#1f2937",
        border: "#243040",
        "border-strong": "#334358",
        ink: "#e6edf6",
        muted: "#94a3b8",
        amber: "#f5a623",
        cyan: "#38bdf8",
        emerald: "#34d399",
        coral: "#fb7185",
        violet: "#a78bfa",
      },
      fontFamily: {
        sans: ['"Inter"', "ui-sans-serif", "system-ui", "sans-serif"],
        mono: ['"JetBrains Mono"', "ui-monospace", "SFMono-Regular", "monospace"],
      },
    },
  },
  plugins: [],
};
