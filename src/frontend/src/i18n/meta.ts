export type SupportedLanguage =
  | "zh-CN"
  | "en-US"
  | "es-ES"
  | "pt-PT"
  | "ru-RU"
  | "ja-JP"
  | "ko-KR"
  | "hi-IN"
  | "de-DE"
  | "fr-FR";

export interface LanguageMeta {
  code: SupportedLanguage;
  nativeName: string;
  englishName: string;
}

export const SUPPORTED_LANGUAGES: LanguageMeta[] = [
  { code: "zh-CN", nativeName: "简体中文", englishName: "Chinese (Simplified)" },
  { code: "en-US", nativeName: "English (US)", englishName: "English (US)" },
  { code: "es-ES", nativeName: "Español", englishName: "Spanish" },
  { code: "pt-PT", nativeName: "Português", englishName: "Portuguese (European)" },
  { code: "ru-RU", nativeName: "Русский", englishName: "Russian" },
  { code: "ja-JP", nativeName: "日本語", englishName: "Japanese" },
  { code: "ko-KR", nativeName: "한국어", englishName: "Korean" },
  { code: "hi-IN", nativeName: "हिन्दी", englishName: "Hindi" },
  { code: "de-DE", nativeName: "Deutsch", englishName: "German" },
  { code: "fr-FR", nativeName: "Français", englishName: "French" },
];
