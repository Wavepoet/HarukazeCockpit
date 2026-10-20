# Tasks

## 1. Modular i18n Scaffold & Baseline Extraction

- [x] 1.1 Create `src/frontend/src/i18n/locales/` directory and extract `zh-CN` dictionary into `locales/zh-CN.ts`, verifying key parity against current `index.ts`
- [x] 1.2 Extract `en-US` dictionary into `locales/en-US.ts` and verify all existing English translations match
- [x] 1.3 Create `src/frontend/src/i18n/meta.ts` defining `SupportedLanguage` type and `SUPPORTED_LANGUAGES` metadata array covering all 10 target languages with native and English names

## 2. Localization Dictionaries for New Languages

- [x] 2.1 Author `src/frontend/src/i18n/locales/es-ES.ts` (Spanish) and verify key coverage with baseline
- [x] 2.2 Author `src/frontend/src/i18n/locales/pt-PT.ts` (European Portuguese) and verify key coverage with baseline
- [x] 2.3 Author `src/frontend/src/i18n/locales/ru-RU.ts` (Russian) and verify key coverage with baseline
- [x] 2.4 Author `src/frontend/src/i18n/locales/ja-JP.ts` (Japanese) and verify key coverage with baseline
- [x] 2.5 Author `src/frontend/src/i18n/locales/ko-KR.ts` (Korean) and verify key coverage with baseline
- [x] 2.6 Author `src/frontend/src/i18n/locales/hi-IN.ts` (Hindi) and verify key coverage with baseline
- [x] 2.7 Author `src/frontend/src/i18n/locales/de-DE.ts` (German) and verify key coverage with baseline
- [x] 2.8 Author `src/frontend/src/i18n/locales/fr-FR.ts` (French) and verify key coverage with baseline

## 3. i18n Core Aggregation & Fallback Layer

- [x] 3.1 Refactor `src/frontend/src/i18n/index.ts` to re-export `SupportedLanguage`, aggregate all 10 locale modules, and provide robust multi-tier fallback `dict[key] || zh-CN[key] || fallback || key`
- [x] 3.2 Update `src/frontend/src/stores/settingsStore.ts` language typing if necessary to support the expanded language codes

## 4. Settings Workspace UI & Integration Verification

- [x] 4.1 Update `src/frontend/src/views/SettingsView.vue` language preference dropdown to dynamically render options from `SUPPORTED_LANGUAGES` using native labels and trigger localized feedback toast
- [x] 4.2 Verify frontend build via `npm run build` or `vite build` without TypeScript errors and test language switching behavior
