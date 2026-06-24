import type { Config } from "tailwindcss";

export default {
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  darkMode: "class",
  theme: {
    extend: {
      fontFamily: { sans: ["Inter", "system-ui", "sans-serif"] },
      colors: {
        base:     "#09060F",
        surface:  "#120C22",
        elevated: "#1A1030",
        input:    "#1C1433",
        border:   "#2A1D50",
        purple: {
          glow:  "#7C3AED",
          mid:   "#8B5CF6",
          light: "#A78BFA",
          pale:  "#C4B5FD",
          faint: "#EDE9FE",
        },
        sub:   "#7C6FA0",
        muted: "#4C3D70",
      },
    },
  },
  plugins: [require("@tailwindcss/typography")],
} satisfies Config;
