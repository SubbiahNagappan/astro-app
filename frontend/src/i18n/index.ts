import { createContext, useContext } from 'react'
import enTerms from './terms/en.json'
import hiTerms from './terms/hi.json'
import taTerms from './terms/ta.json'
import en, { type UiKey, type UiStrings } from './ui/en'
import hi from './ui/hi'
import ta from './ui/ta'

export type Lang = 'en' | 'hi' | 'ta'
export type { UiKey }
type Terms = typeof enTerms

export const LANGS: { code: Lang; label: string; locale: string }[] = [
  { code: 'en', label: 'English', locale: 'en-IN' },
  { code: 'hi', label: 'हिन्दी', locale: 'hi-IN' },
  { code: 'ta', label: 'தமிழ்', locale: 'ta-IN' },
]

const UI: Record<Lang, UiStrings> = { en, hi, ta }
const TERMS: Record<Lang, Terms> = { en: enTerms, hi: hiTerms, ta: taTerms }
const STORAGE_KEY = 'lang'

export const initialLang = (): Lang => {
  const saved = localStorage.getItem(STORAGE_KEY)
  return LANGS.some((l) => l.code === saved) ? (saved as Lang) : 'en'
}
export const saveLang = (lang: Lang) => {
  localStorage.setItem(STORAGE_KEY, lang)
  document.documentElement.lang = lang
}

/** English planet name as used in the API chart grids ("Sun".."Ketu") -> index 0..8. */
const PLANET_INDEX = Object.fromEntries(enTerms.planets.map((p, i) => [p, i])) as Record<string, number>

export function makeI18n(lang: Lang) {
  const ui = UI[lang]
  const terms = TERMS[lang]
  const locale = LANGS.find((l) => l.code === lang)!.locale
  const pick = (list: string[], i: number, fallback: string[]) => list[i] ?? fallback[i] ?? String(i)

  const t = (key: UiKey, vars?: Record<string, string | number>) =>
    (ui[key] ?? en[key]).replace(/\{(\w+)\}/g, (_, k: string) => String(vars?.[k] ?? `{${k}}`))

  /** Translate an API code-derived key; use the API's English text if this build has no such key. */
  const tr = (key: string, fallback: string) => (key in en ? t(key as UiKey) : fallback)

  const term = {
    planet: (i: number) => pick(terms.planets, i, enTerms.planets),
    planetShort: (i: number) => pick(terms.planetsShort, i, enTerms.planetsShort),
    /** For chart grid entries: an English planet name or "Asc". */
    gridShort: (name: string) =>
      name === 'Asc' ? t('chart.lagnaShort') : name in PLANET_INDEX ? term.planetShort(PLANET_INDEX[name]) : name,
    sign: (i: number) => pick(terms.signs, i, enTerms.signs),
    signShort: (i: number) => pick(terms.signsShort, i, enTerms.signsShort),
    /** 1-based, like the API. */
    nakshatra: (n: number) => pick(terms.nakshatras, n - 1, enTerms.nakshatras),
    nakshatras: terms.nakshatras,
    tithi: (n: number) => pick(terms.tithis, n - 1, enTerms.tithis),
    yoga: (n: number) => pick(terms.yogas, n - 1, enTerms.yogas),
    karana: (n: number) => pick(terms.karanas, n - 1, enTerms.karanas),
    day: (i: number) => pick(terms.days, i, enTerms.days),
    paksha: (i: number) => pick(terms.pakshas, i, enTerms.pakshas),
  }

  const fmtDateTime = (iso: string | null) =>
    iso
      ? new Date(iso).toLocaleString(locale, { day: 'numeric', month: 'short', hour: '2-digit', minute: '2-digit' })
      : '—'
  const fmtLongDate = (isoDate: string) =>
    new Date(isoDate + 'T12:00').toLocaleDateString(locale, { day: 'numeric', month: 'long', year: 'numeric' })

  /** Raw (uninterpolated) UI strings whose keys start with one of the prefixes, for server-rendered output. */
  const rawStrings = (prefixes: string[]) =>
    Object.fromEntries(
      (Object.keys(en) as UiKey[]).filter((k) => prefixes.some((p) => k.startsWith(p))).map((k) => [k, ui[k] ?? en[k]]),
    )

  return { lang, locale, t, tr, term, fmtDateTime, fmtLongDate, rawStrings }
}

export type I18n = ReturnType<typeof makeI18n> & { setLang: (l: Lang) => void }

export const I18nContext = createContext<I18n | null>(null)

export function useI18n(): I18n {
  const ctx = useContext(I18nContext)
  if (!ctx) throw new Error('useI18n must be used inside <LangProvider>')
  return ctx
}
