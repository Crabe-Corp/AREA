import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useState,
  type ReactNode,
} from 'react';
import en from './locales/en.json';
import fr from './locales/fr.json';

export type LocaleCode = 'fr' | 'en';
export type TranslationDictionary = typeof fr;

const DICTIONARIES: Record<LocaleCode, TranslationDictionary> = {
  fr,
  en,
};

const LOCALE_STORAGE_KEY = 'solar_locale';

export function readStoredLocale(): LocaleCode {
  if (typeof window === 'undefined') return 'fr';
  const saved = window.localStorage.getItem(LOCALE_STORAGE_KEY);
  if (saved === 'fr' || saved === 'en') return saved;
  return window.navigator.language.toLowerCase().startsWith('en') ? 'en' : 'fr';
}

export function getDictionary(locale?: LocaleCode): TranslationDictionary {
  return DICTIONARIES[locale ?? readStoredLocale()];
}

export function formatMessage(
  template: string,
  params?: Record<string, string | number>,
): string {
  if (!params) return template;
  return template.replace(/\{(\w+)\}/g, (_match, key: string) =>
    params[key] !== undefined ? String(params[key]) : `{${key}}`,
  );
}

interface I18nContextValue {
  locale: LocaleCode;
  dict: TranslationDictionary;
  setLocale: (next: LocaleCode) => void;
  toggleLocale: () => void;
  fmt: (template: string, params?: Record<string, string | number>) => string;
}

const I18nContext = createContext<I18nContextValue>({
  locale: 'fr',
  dict: fr,
  setLocale: () => undefined,
  toggleLocale: () => undefined,
  fmt: formatMessage,
});

export function I18nProvider({ children }: { children: ReactNode }) {
  const [locale, setLocaleState] = useState<LocaleCode>(readStoredLocale);

  const setLocale = useCallback((next: LocaleCode) => {
    setLocaleState(next);
    window.localStorage.setItem(LOCALE_STORAGE_KEY, next);
    document.documentElement.lang = next;
  }, []);

  const toggleLocale = useCallback(() => {
    setLocale(locale === 'fr' ? 'en' : 'fr');
  }, [locale, setLocale]);

  useEffect(() => {
    document.documentElement.lang = locale;
    window.localStorage.setItem(LOCALE_STORAGE_KEY, locale);
  }, [locale]);

  const value = useMemo<I18nContextValue>(
    () => ({
      locale,
      dict: DICTIONARIES[locale],
      setLocale,
      toggleLocale,
      fmt: formatMessage,
    }),
    [locale, setLocale, toggleLocale],
  );

  return <I18nContext.Provider value={value}>{children}</I18nContext.Provider>;
}

export function useI18n(): I18nContextValue {
  return useContext(I18nContext);
}

export function LanguageSwitchButton() {
  const { dict, toggleLocale } = useI18n();
  return (
    <button
      type="button"
      className="icon-btn"
      onClick={toggleLocale}
      aria-label={dict.common.switchLangAria}
      title={dict.common.switchLangAria}
    >
      <strong>{dict.common.switchToLang}</strong>
    </button>
  );
}
