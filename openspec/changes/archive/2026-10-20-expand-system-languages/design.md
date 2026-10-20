# Design

## Context

See `proposal.md` for overall motivation. Currently, `src/frontend/src/i18n/index.ts` holds all dictionary mappings for `zh-CN` and `en-US` in a single 1,212-line file. Components consume translations via `const { t, currentLang } = useI18n()`. Language preference is stored in `settingsStore.language` and persisted in `localStorage` under key `hz_language`. Adding 8 new languages (~450+ keys each) directly into `index.ts` would result in an unmaintainable 6,000+ line monolith.

## Goals / Non-Goals

**Goals:**
- Modularize i18n storage into dedicated per-locale files under `src/frontend/src/i18n/locales/`.
- Provide complete translation coverage for 10 languages:
  1. `zh-CN`: 简体中文 (Chinese Simplified)
  2. `en-US`: English (US)
  3. `es-ES`: Español (Spanish)
  4. `pt-PT`: Português (Portuguese European)
  5. `ru-RU`: Русский (Russian)
  6. `ja-JP`: 日本語 (Japanese)
  7. `ko-KR`: 한국어 (Korean)
  8. `hi-IN`: हिन्दी (Hindi)
  9. `de-DE`: Deutsch (German)
  10. `fr-FR`: Français (French)
- Centralize language metadata in `src/frontend/src/i18n/meta.ts` for clean UI rendering.
- Dynamically render native language options in `SettingsView.vue` with native names (e.g., `日本語 (ja-JP)`).
- Preserve 100% backward compatibility with existing `useI18n()` callers across all views.
- Ensure strict multi-tier fallback resolution without runtime exceptions or blank labels.

**Non-Goals:**
- Dynamically loading translations from external CDNs or remote APIs: all dictionaries remain bundled locally to ensure air-gapped / intranet deployment readiness.
- Hardcoded backend agent prompt language mutation: agent responses will naturally follow the operator's conversational language.

## Decisions

### Decision 1: Modular File Structure vs. Single JSON/TS Bundle
- **Choice**: Separate TypeScript modules under `src/frontend/src/i18n/locales/<locale>.ts`.
- **Rationale**: Isolates language maintenance, allows individual language contributions without merge conflicts, and maintains TypeScript static typing and autocompletion.
- **Alternatives Considered**:
  - Keep everything in `index.ts`: File would exceed 6,000 lines, slowing down IDEs and making diffs difficult.
  - JSON files: Loses TypeScript type safety, requires JSON loader configurations, and prevents shared constants.

### Decision 2: Synchronous Local Imports vs. Dynamic Async Chunk Loading
- **Choice**: Direct synchronous bundle import in `src/frontend/src/i18n/index.ts`.
- **Rationale**: Total dictionary footprint across all 10 languages is ~350KB uncompressed (~60KB gzipped). Synchronous imports eliminate flash of unstyled/untranslated text (FOUT) upon startup or immediate language switching, which is critical for an SRE operational dashboard.
- **Alternatives Considered**:
  - Dynamic `import()` per locale: Introduces loading states, skeleton placeholders, and potential failure modes in offline environments.

### Decision 3: Language Metadata Decoupling (`meta.ts`)
- **Choice**: A lightweight metadata array `SUPPORTED_LANGUAGES` in `src/frontend/src/i18n/meta.ts` containing `code`, `nativeName`, `englishName`, and optional flag / direction hints.
- **Rationale**: Enables any UI component (e.g. `SettingsView.vue` or header switcher) to iterate over available languages cleanly without hardcoding `<option>` tags or importing giant dictionary objects.

### Decision 4: Cascading Fallback Strategy
- **Choice**: In `useI18n().t(key, params?, fallback?)`, evaluate:
  ```typescript
  const dict = translations[lang] || translations["zh-CN"];
  let text = dict[key] || translations["zh-CN"]?.[key] || fallback || key;
  ```
- **Rationale**: If a new feature adds a translation key in `zh-CN` before translators localize other languages, other locales will automatically fall back to `zh-CN` rather than rendering a raw key path or empty string.

## Risks / Trade-offs

- **[Risk] Text overflow in verbose languages (e.g. German, Russian)**: German compound words and Cyrillic phrases tend to be 30-50% longer than English and Chinese, potentially overflowing fixed-width buttons or sidebars.
  - *Mitigation*: Audit sidebar navigation badges, modal action buttons, and table headers; ensure responsive `truncate`, `min-w`, and flex wrap rules are in place.
- **[Risk] Typographical errors or awkward machine translations**:
  - *Mitigation*: Use accurate SRE / DevOps industry terminology for all 8 target languages (e.g., Japanese: 障害対応 / 構成変更; German: Wartung / Fehlerbehebung; Spanish: Diagnóstico / Configuración).
- **[Risk] Missing translation keys causing runtime degradation**:
  - *Mitigation*: The fallback mechanism guarantees non-null strings; unit tests will verify key parity between `zh-CN` and all other locale files.
