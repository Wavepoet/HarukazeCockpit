import { defineStore } from "pinia";
import { ref } from "vue";

export type SkinTheme = "warm" | "warm-dark" | "notion" | "notion-dark";

export const useThemeStore = defineStore("theme", () => {
  const currentTheme = ref<SkinTheme>("warm");

  function applyTheme(theme: SkinTheme) {
    currentTheme.value = theme;
    if (typeof document !== "undefined") {
      document.documentElement.setAttribute("data-theme", theme);
    }
    try {
      localStorage.setItem("hzrukaze_skin_theme", theme);
    } catch {
      // ignore storage access errors
    }
  }

  function initTheme() {
    let saved: SkinTheme | null = null;
    try {
      saved = localStorage.getItem("hzrukaze_skin_theme") as SkinTheme | null;
    } catch {
      saved = null;
    }
    const validThemes: SkinTheme[] = ["warm", "warm-dark", "notion", "notion-dark"];
    const themeToApply = validThemes.includes(saved as SkinTheme) ? (saved as SkinTheme) : "warm";
    applyTheme(themeToApply);
  }

  function toggleTheme() {
    const cycleMap: Record<SkinTheme, SkinTheme> = {
      warm: "warm-dark",
      "warm-dark": "notion",
      notion: "notion-dark",
      "notion-dark": "warm",
    };
    applyTheme(cycleMap[currentTheme.value] || "warm");
  }

  return {
    currentTheme,
    applyTheme,
    initTheme,
    toggleTheme,
  };
});

