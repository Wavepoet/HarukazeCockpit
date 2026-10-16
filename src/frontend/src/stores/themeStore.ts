import { defineStore } from "pinia";
import { ref } from "vue";

export type SkinTheme =
  | "warm"
  | "warm-dark"
  | "hzrukaze"
  | "hzrukaze-dark"
  | "pure-light"
  | "pure-dark"
  | "blue-pink"
  | "glassmorphism";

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
    let saved: string | null = null;
    try {
      saved = localStorage.getItem("hzrukaze_skin_theme");
    } catch {
      saved = null;
    }
    // Backward-compatibility: map legacy "notion" / "notion-dark" to "hzrukaze" / "hzrukaze-dark"
    if (saved === "notion") saved = "hzrukaze";
    if (saved === "notion-dark") saved = "hzrukaze-dark";

    const validThemes: SkinTheme[] = [
      "warm",
      "warm-dark",
      "hzrukaze",
      "hzrukaze-dark",
      "pure-light",
      "pure-dark",
      "blue-pink",
      "glassmorphism",
    ];
    const themeToApply = validThemes.includes(saved as SkinTheme) ? (saved as SkinTheme) : "warm";
    applyTheme(themeToApply);
  }

  function toggleTheme() {
    const cycleMap: Record<SkinTheme, SkinTheme> = {
      warm: "warm-dark",
      "warm-dark": "hzrukaze",
      hzrukaze: "hzrukaze-dark",
      "hzrukaze-dark": "pure-light",
      "pure-light": "pure-dark",
      "pure-dark": "blue-pink",
      "blue-pink": "glassmorphism",
      glassmorphism: "warm",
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

