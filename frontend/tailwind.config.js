/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{js,jsx}"],
  theme: {
    extend: {
      colors: {
        forest: "#163D32",
        forestDark: "#102C24",
        sage: "#789B83",
        terracotta: "#C76D4B",
        linen: "#F5F3EB",
        surface: "#FFFFFF",
        ink: "#202B25",
        muted: "#68756D",
        borderStone: "#DDE3DA",
        success: "#27834D",
        warning: "#B7791F",
        error: "#C24141",
      },
      fontFamily: {
        sans: ['"DM Sans"', "system-ui", "-apple-system", "sans-serif"],
        heading: ["Manrope", '"DM Sans"', "system-ui", "sans-serif"],
        editorial: ["Fraunces", "Georgia", "serif"],
      },
    },
  },
  plugins: [],
};
