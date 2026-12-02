/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{js,ts,jsx,tsx}"],
  darkMode: "class",
  theme: {
    extend: {
      fontFamily: {
        sans: ["Poppins", "system-ui", "-apple-system", "sans-serif"],
      },
      colors: {
        surface: {
          DEFAULT: "#121212",
          card: "#1A1A1F",
          elevated: "#222228",
          border: "#2C2C35",
        },
      },
    },
  },
  plugins: [],
};
