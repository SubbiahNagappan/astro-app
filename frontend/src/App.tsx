import { NavLink, Navigate, Route, Routes } from 'react-router-dom'
import { LANGS, useI18n, type Lang } from './i18n'
import BirthChart from './pages/BirthChart'
import Matching from './pages/Matching'
import Panchang from './pages/Panchang'
import logo from '../public/seyon-astrology-logo.png'

const link = ({ isActive }: { isActive: boolean }) =>
  `px-3 py-2 rounded-lg ${isActive ? 'bg-orange-700 text-white' : 'hover:bg-amber-100'}`

export default function App() {
  const { t, lang, setLang } = useI18n()
  return (
    <div className="min-h-screen">
      <header className="bg-white border-b border-amber-200 print:hidden">
        <div className="max-w-6xl mx-auto px-4 py-3 flex flex-wrap items-center gap-4">
          <NavLink to="/" className="shrink-0">
            <img src={logo} alt={t('app.title')} className="h-20 w-auto rounded" />
          </NavLink>
          <nav className="flex gap-1">
            <NavLink to="/chart" className={link}>{t('nav.chart')}</NavLink>
            <NavLink to="/panchang" className={link}>{t('nav.panchang')}</NavLink>
            <NavLink to="/matching" className={link}>{t('nav.matching')}</NavLink>
          </nav>
          <select
            aria-label={t('app.language')}
            className="input !w-auto ml-auto text-sm"
            value={lang}
            onChange={(e) => setLang(e.target.value as Lang)}
          >
            {LANGS.map((l) => <option key={l.code} value={l.code}>{l.label}</option>)}
          </select>
        </div>
      </header>
      <main className="max-w-6xl mx-auto px-4 py-6 print:p-0 print:max-w-none">
        <Routes>
          <Route path="/" element={<Navigate to="/chart" replace />} />
          <Route path="/chart" element={<BirthChart />} />
          <Route path="/panchang" element={<Panchang />} />
          <Route path="/matching" element={<Matching />} />
        </Routes>
      </main>
      <footer className="text-center text-xs text-stone-500 pb-6">
        {t('app.footer')}
      </footer>
    </div>
  )
}
