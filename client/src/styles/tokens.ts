/* ── FinBot Design Tokens ────────────────────────────────────
   Single source of truth mirroring server/styles/tokens.py.
   Used by components that need raw values (SVG charts, etc.).
   Tailwind classes (bg-accent, text-primary, …) cover most cases. */

export const BG = "#0a0a0b";
export const SURFACE = "#16161a";
export const SURFACE_2 = "rgba(255,255,255,0.025)";
export const TEXT_PRIMARY = "#e8e6e1";
export const TEXT_SECONDARY = "rgba(232,230,225,0.6)";
export const TEXT_TERTIARY = "rgba(232,230,225,0.4)";
export const ACCENT = "#d9a864";
export const ACCENT_DARK = "#b8864a";
export const ON_ACCENT = "#1a1208";
export const SUCCESS = "#7fc99a";
export const WARNING = "#f0c97a";
export const DANGER = "#e08a7a";
export const BORDER = "rgba(255,255,255,0.06)";
export const BORDER_STRONG = "rgba(255,255,255,0.10)";

/* Donut / category chart palette */
export const DONUT_COLORS = [
  "#d9a864", "#7fc99a", "#e08a7a", "#a5b4fc",
  "#f0c97a", "#67e8f9", "#c084fc", "#fb923c",
];

/* Category → emoji for display */
export const CATEGORY_ICONS: Record<string, string> = {
  food: "🍽️",
  transport: "🚗",
  entertainment: "🎬",
  shopping: "🛍️",
  bills: "🏠",
  health: "💊",
  education: "📚",
  other: "📦",
};
