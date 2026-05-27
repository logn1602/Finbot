import type { Config } from "tailwindcss";

const config: Config = {
  content: ["./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        bg: "#0a0a0b",
        surface: "#16161a",
        "surface-2": "rgba(255,255,255,0.025)",
        primary: "#e8e6e1",
        secondary: "rgba(232,230,225,0.6)",
        tertiary: "rgba(232,230,225,0.4)",
        accent: "#d9a864",
        "accent-dark": "#b8864a",
        "on-accent": "#1a1208",
        success: "#7fc99a",
        warning: "#f0c97a",
        danger: "#e08a7a",
        border: "rgba(255,255,255,0.06)",
        "border-strong": "rgba(255,255,255,0.10)",
      },
      fontFamily: {
        display: ["var(--font-fraunces)", "Georgia", "serif"],
        sans: ["var(--font-inter)", "system-ui", "sans-serif"],
        mono: ["var(--font-jetbrains)", "ui-monospace", "monospace"],
      },
      borderRadius: {
        "bubble-bot": "4px 18px 18px 18px",
        "bubble-user": "18px 4px 18px 18px",
      },
      keyframes: {
        "mic-pulse": {
          "0%": { boxShadow: "0 0 0 0 rgba(224,138,122,0.5)" },
          "70%": { boxShadow: "0 0 0 10px rgba(224,138,122,0)" },
          "100%": { boxShadow: "0 0 0 0 rgba(224,138,122,0)" },
        },
        "typing-dot": {
          "0%, 80%, 100%": { transform: "scale(0.6)", opacity: "0.4" },
          "40%": { transform: "scale(1)", opacity: "1" },
        },
        "fade-in": {
          from: { opacity: "0", transform: "translateY(8px)" },
          to: { opacity: "1", transform: "translateY(0)" },
        },
      },
      animation: {
        "mic-pulse": "mic-pulse 1.4s ease infinite",
        "typing-dot": "typing-dot 1.4s ease-in-out infinite",
        "fade-in": "fade-in 0.3s ease-out",
      },
    },
  },
  plugins: [],
};

export default config;
