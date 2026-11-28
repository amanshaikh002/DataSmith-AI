import type { Config } from "tailwindcss";

export default {
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      fontFamily: { sans: ["Inter", "system-ui", "sans-serif"] },
      colors: {
        infera: {
          bg: "#08090D",
          bg2: "#0D0F15",
          card: "#11131B",
          cardHover: "#171A24",
          border: "rgba(255,255,255,0.08)",
          textPrimary: "#F5F5F7",
          textSecondary: "#9CA3AF",
          accent1: "#6366F1",
          accent2: "#8B5CF6",
          accent3: "#A78BFA",
        },
      },
    },
  },
  plugins: [],
} satisfies Config;
