/** @type {import('tailwindcss').Config} */
module.exports = {
  content: ["./src/**/*.{js,ts,jsx,tsx,mdx}"],
  theme: {
    extend: {
      colors: {
        ink: "#12141A",       // deep charcoal background
        surface: "#1B1E27",   // card/panel background
        surface2: "#242833",  // raised surface
        border: "#2E323F",
        parchment: "#EDEAE4", // warm off-white text
        muted: "#9AA0AE",
        accent: "#5B6EF5",    // indigo — primary actions
        accentDim: "#3D4BB3",
        good: "#7FA98C",      // sage green — strong scores
        warn: "#E8A33D",      // amber — needs improvement
        bad: "#D9694F",       // muted terracotta-red — weak scores
      },
      fontFamily: {
        display: ["Sora", "sans-serif"],
        body: ["Inter", "sans-serif"],
        mono: ["IBM Plex Mono", "monospace"],
      },
      borderRadius: {
        card: "14px",
      },
    },
  },
  plugins: [],
};
