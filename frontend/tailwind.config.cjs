// AI Generated Start
/** @type {import('tailwindcss').Config} */
module.exports = {
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        ginger: {
          50: "#fffaf0",
          100: "#fef3d6",
          200: "#f5d9af",
          300: "#f0c878",
          400: "#eab84b",
          500: "#d9a43d",
        },
        coffee: {
          700: "#6b3d24",
          800: "#5a2f15",
          900: "#451e02",
        },
        cream: {
          50: "#fffaf0",
          100: "#f5d9af",
        },
        rust: {
          400: "#e07a5f",
          500: "#c45c3e",
          600: "#a84832",
          700: "#8c3a28",
        },
      },
      fontFamily: {
        display: [
          '"Bricolage Grotesque"',
          "Inter",
          "PingFang SC",
          "Microsoft YaHei",
          "system-ui",
          "sans-serif",
        ],
        sans: [
          "Inter",
          "Noto Sans SC",
          "PingFang SC",
          "Microsoft YaHei",
          "system-ui",
          "sans-serif",
        ],
        mono: ['"JetBrains Mono"', "ui-monospace", "SFMono-Regular", "monospace"],
      },
      fontSize: {
        caption: ["0.8125rem", { lineHeight: "1.5", fontWeight: "400" }],
        body: ["0.9375rem", { lineHeight: "1.6", fontWeight: "400" }],
        "body-sm": ["0.875rem", { lineHeight: "1.55", fontWeight: "400" }],
      },
      letterSpacing: {
        display: "-0.03em",
        "display-tight": "-0.04em",
      },
      boxShadow: {
        sm: "0 1px 2px rgba(69, 30, 2, 0.06)",
        card: "0 12px 40px -16px rgba(69, 30, 2, 0.14)",
        ginger: "0 18px 50px -20px rgba(234, 184, 75, 0.45)",
      },
      animation: {
        "pulse-soft": "pulseSoft 2.4s ease-in-out infinite",
        shimmer: "shimmer 3s linear infinite",
      },
      keyframes: {
        pulseSoft: {
          "0%, 100%": { boxShadow: "0 0 0 0 rgba(234, 184, 75, 0.35)" },
          "50%": { boxShadow: "0 0 0 8px rgba(234, 184, 75, 0.08)" },
        },
        shimmer: {
          "0%": { backgroundPosition: "200% 0" },
          "100%": { backgroundPosition: "-200% 0" },
        },
      },
      backgroundSize: {
        shimmer: "200% 100%",
      },
    },
  },
  plugins: [],
};
// AI Generated End
