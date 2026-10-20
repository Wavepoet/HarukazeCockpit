import { computed } from "vue";
import { useSettingsStore } from "../stores/settingsStore";
import { SupportedLanguage, SUPPORTED_LANGUAGES, LanguageMeta } from "./meta";

import zhCN from "./locales/zh-CN";
import enUS from "./locales/en-US";
import esES from "./locales/es-ES";
import ptPT from "./locales/pt-PT";
import ruRU from "./locales/ru-RU";
import jaJP from "./locales/ja-JP";
import koKR from "./locales/ko-KR";
import hiIN from "./locales/hi-IN";
import deDE from "./locales/de-DE";
import frFR from "./locales/fr-FR";

export type { SupportedLanguage, LanguageMeta };
export { SUPPORTED_LANGUAGES };

export const translations: Record<SupportedLanguage, Record<string, string>> = {
  "zh-CN": zhCN,
  "en-US": enUS,
  "es-ES": esES,
  "pt-PT": ptPT,
  "ru-RU": ruRU,
  "ja-JP": jaJP,
  "ko-KR": koKR,
  "hi-IN": hiIN,
  "de-DE": deDE,
  "fr-FR": frFR,
};

export function useI18n() {
  const settingsStore = useSettingsStore();

  const currentLang = computed<SupportedLanguage>(() => {
    return (settingsStore.language as SupportedLanguage) || "zh-CN";
  });

  function t(key: string, params?: Record<string, string | number>, fallback?: string): string {
    const lang = currentLang.value;
    const dict = translations[lang] || translations["zh-CN"];
    let text = dict[key] || translations["zh-CN"][key] || fallback || key;
    if (params) {
      for (const [k, v] of Object.entries(params)) {
        text = text.replace(new RegExp(`\\{${k}\\}`, "g"), String(v));
      }
    }
    return text;
  }

  return {
    t,
    currentLang,
  };
}
