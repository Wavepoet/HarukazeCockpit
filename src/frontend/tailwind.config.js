/** @type {import('tailwindcss').Config} */
export default {
  content: [
    "./index.html",
    "./src/**/*.{vue,js,ts,jsx,tsx}",
  ],
  darkMode: ["selector", '[data-theme="notion-dark"]'],
  theme: {
    extend: {
      colors: {
        theme: {
          bg: "var(--theme-bg-stage)",
          card: "var(--theme-bg-card)",
          sidebar: "var(--theme-bg-sidebar)",
          border: "var(--theme-border)",
          title: "var(--theme-text-title)",
          body: "var(--theme-text-body)",
          muted: "var(--theme-text-muted)",
          primary: "var(--theme-primary)",
          accent: "var(--theme-accent)",
          danger: "var(--theme-danger)",
          success: "var(--theme-success)",
        },
      },
      borderRadius: {
        theme: "var(--theme-radius)",
        "theme-sm": "var(--theme-radius-sm)",
      },
      boxShadow: {
        theme: "var(--theme-shadow)",
      },
    },
  },
  plugins: [],
}
