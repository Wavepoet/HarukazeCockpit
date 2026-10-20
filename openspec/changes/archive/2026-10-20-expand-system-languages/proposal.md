# Proposal

## Why

The hzrukazeCockpit console currently supports only Simplified Chinese (`zh-CN`) and English (`en-US`), with all ~450+ translation keys embedded in a single monolithic 73KB TypeScript file. To enable global SRE operators and multilingual infrastructure teams to operate the cockpit seamlessly, the system needs to expand language support to 8 additional major global languages while refactoring the frontend internationalization architecture into modular locale definitions with native language metadata and reliable fallback chains.

## What Changes

- **Expand Supported Languages**: Add 8 new language packs:
  - Spanish (`es-ES` - Español)
  - European Portuguese (`pt-PT` - Português)
  - Russian (`ru-RU` - Русский)
  - Japanese (`ja-JP` - 日本語)
  - Korean (`ko-KR` - 한국어)
  - Hindi (`hi-IN` - हिन्दी)
  - German (`de-DE` - Deutsch)
  - French (`fr-FR` - Français)
- **Modularize i18n Architecture**: Extract the single monolithic `src/frontend/src/i18n/index.ts` into individual locale dictionary modules under `src/frontend/src/i18n/locales/` (`zh-CN.ts`, `en-US.ts`, `es-ES.ts`, `pt-PT.ts`, `ru-RU.ts`, `ja-JP.ts`, `ko-KR.ts`, `hi-IN.ts`, `de-DE.ts`, `fr-FR.ts`).
- **Language Metadata & Dynamic UI Selector**: Introduce a centralized metadata registry `src/frontend/src/i18n/meta.ts` detailing language codes, native names, and English labels. Update `SettingsView.vue` to dynamically render the language dropdown with native language labels (e.g., `日本語 (ja-JP)`, `Español (es-ES)`).
- **Graceful Fallback Chain**: Maintain the reactive `useI18n()` composable interface with guaranteed fallback order: `dict[key] || translations["zh-CN"][key] || fallback || key`.

## Capabilities

### Modified Capabilities
- `web-cockpit-frontend`: Expand system language support from 2 to 10 languages, modularize locale bundle definitions, and provide native language labels in the Settings language selector.

## Impact

- **Frontend Codebase**:
  - `src/frontend/src/i18n/index.ts`: Refactored to aggregate modular locale imports, export `SupportedLanguage`, and retain backward compatibility for `useI18n()`.
  - `src/frontend/src/i18n/meta.ts`: New metadata file defining available languages and native labels.
  - `src/frontend/src/i18n/locales/*.ts`: 10 distinct locale dictionary files.
  - `src/frontend/src/views/SettingsView.vue`: Updated to dynamically render the expanded language options and provide localized toast notifications upon switching.
- **Backend & Agent Runtime**: No breaking changes. Agent chat language continues to respond naturally based on user input without requiring hardcoded backend prompt mutations.
