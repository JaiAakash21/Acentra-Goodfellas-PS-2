'use client';

import React, { createContext, useContext, useState } from 'react';
import { en, TranslationKeys } from './en';
import { ta } from './ta';
import { hi } from './hi';

export type Language = 'EN' | 'TA' | 'HI';

interface LanguageContextType {
  language: Language;
  setLanguage: (lang: Language) => void;
  t: TranslationKeys;
}

const translations: Record<Language, TranslationKeys> = {
  EN: en,
  TA: ta,
  HI: hi,
};

const LanguageContext = createContext<LanguageContextType>({
  language: 'EN',
  setLanguage: () => {},
  t: en,
});

export const LanguageProvider = ({ children }: { children: React.ReactNode }) => {
  const [language, setLanguage] = useState<Language>('EN');

  return (
    <LanguageContext.Provider
      value={{
        language,
        setLanguage,
        t: translations[language] || en,
      }}
    >
      {children}
    </LanguageContext.Provider>
  );
};

export const useLanguage = () => useContext(LanguageContext);
