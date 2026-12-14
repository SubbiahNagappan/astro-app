import { useEffect, useMemo, useState, type ReactNode } from 'react'
import { I18nContext, initialLang, makeI18n, saveLang, type Lang } from '.'

export default function LangProvider({ children }: { children: ReactNode }) {
  const [lang, setLang] = useState<Lang>(initialLang)
  useEffect(() => saveLang(lang), [lang])
  const value = useMemo(() => ({ ...makeI18n(lang), setLang }), [lang])
  return <I18nContext.Provider value={value}>{children}</I18nContext.Provider>
}
