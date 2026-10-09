import type { Config } from "tailwindcss";

const config: Config = {
  content: ["./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        ink: {
          50: "#f6f7f9", 100: "#eceef2", 200: "#d5d9e2", 300: "#b0b8c9",
          400: "#8591aa", 500: "#66738f", 600: "#515c76", 700: "#424b60",
          800: "#394051", 900: "#333945", 950: "#22252e",
        },
        teal: {
          50: "#eefbfa", 100: "#d4f5f3", 200: "#aeeae8", 300: "#77d9d8",
          400: "#3fbfc0", 500: "#24a3a6", 600: "#1b8286", 700: "#1a686c",
          800: "#1a5458", 900: "#1a474a", 950: "#09282c",
        },
        amber: {
          50: "#fffbeb", 100: "#fef3c7", 200: "#fde68a", 300: "#fcd34d",
          400: "#fbbf24", 500: "#f59e0b", 600: "#d97706", 700: "#b45309",
          800: "#92400e", 900: "#78350f",
        },
      },
      fontFamily: {
        sans: ["ui-sans-serif", "system-ui", "-apple-system", "Segoe UI", "Roboto", "Noto Sans", "sans-serif"],
      },
    },
  },
  plugins: [],
};
export default config;
