/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        ivory: "#FAF8F4",
        parchment: "#F3EDE2",
        sand: "#E6DEC8",
        maritime: {
          950: "#0D202A",
          900: "#142F3D",
          800: "#1D4356",
          700: "#275870",
          100: "#E8F0F4",
        },
        gold: {
          700: "#8A6118",
          600: "#B28228",
          500: "#C89B3C",
          400: "#D9B45A",
          100: "#FBF4E4",
        },
        hardwood: {
          800: "#4F2311",
          700: "#6E3219",
          100: "#F5EAE4",
        },
        jade: {
          700: "#1A5A52",
          600: "#24736A",
          100: "#E6F4F1",
        },
      },
      fontFamily: {
        sans: [
          "Inter",
          "ui-sans-serif",
          "system-ui",
          "-apple-system",
          "PingFang SC",
          "Noto Sans SC",
          "sans-serif",
        ],
        serif: [
          "Georgia",
          "Cambria",
          "Songti SC",
          "Noto Serif SC",
          "serif",
        ],
        mono: [
          "JetBrains Mono",
          "ui-monospace",
          "SFMono-Regular",
          "Menlo",
          "monospace",
        ],
      },
    },
  },
  plugins: [],
};
