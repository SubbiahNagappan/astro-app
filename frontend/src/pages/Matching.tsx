import { useState } from 'react'
import { api, type BirthInput, type MatchPerson, type MatchResponse, type PersonStar } from '../api'
import BirthForm from '../components/BirthForm'
import { useI18n } from '../i18n'

type Mode = 'birth' | 'star'

function PersonInput({ label, onChange }: { label: string; onChange: (p: MatchPerson | null) => void }) {
  const { t, term } = useI18n()
  const [mode, setMode] = useState<Mode>('birth')
  const [birth, setBirth] = useState<BirthInput | null>(null)
  const [nak, setNak] = useState(1)
  const [pada, setPada] = useState(1)

  const emit = (m: Mode, b = birth, n = nak, p = pada) =>
    onChange(m === 'birth' ? (b ? { birth: b } : null) : { nakshatra: n, pada: p })

  return (
    <div className="card space-y-3">
      <div className="flex items-center justify-between">
        <h3 className="font-semibold text-lg">{label}</h3>
        <select className="input !w-auto text-sm" value={mode} onChange={(e) => { const m = e.target.value as Mode; setMode(m); emit(m) }}>
          <option value="birth">{t('match.birthDetails')}</option>
          <option value="star">{t('match.onlyStar')}</option>
        </select>
      </div>
      {mode === 'birth' ? (
        <BirthForm onChange={(b) => { setBirth(b); emit('birth', b) }} />
      ) : (
        <div className="grid grid-cols-[1fr_auto] gap-3">
          <div>
            <label className="label">{t('chart.nakshatra')}</label>
            <select className="input" value={nak} onChange={(e) => { const n = +e.target.value; setNak(n); emit('star', birth, n) }}>
              {term.nakshatras.map((n, i) => <option key={i} value={i + 1}>{n}</option>)}
            </select>
          </div>
          <div>
            <label className="label">{t('chart.pada')}</label>
            <select className="input" value={pada} onChange={(e) => { const p = +e.target.value; setPada(p); emit('star', birth, nak, p) }}>
              {[1, 2, 3, 4].map((p) => <option key={p}>{p}</option>)}
            </select>
          </div>
        </div>
      )}
    </div>
  )
}

function StarSummary({ who, s }: { who: string; s: PersonStar }) {
  const { t, term } = useI18n()
  return (
    <div className="text-sm">
      <b>{who}:</b> {t('match.star', { nakshatra: term.nakshatra(s.nakshatra_index), pada: s.pada, rasi: term.sign(s.rasi_index) })}
      {s.manglik && (
        <span className={s.manglik.is_manglik && !s.manglik.cancelled ? 'text-red-700' : 'text-stone-500'}>
          {' · '}{t(`manglik.${s.manglik.code}`)}
        </span>
      )}
    </div>
  )
}

export default function Matching() {
  const { t, tr } = useI18n()
  const [boy, setBoy] = useState<MatchPerson | null>(null)
  const [girl, setGirl] = useState<MatchPerson | null>(null)
  const [method, setMethod] = useState<'ashtakoota' | 'porutham' | 'both'>('both')
  const [result, setResult] = useState<MatchResponse | null>(null)
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)

  const run = async () => {
    if (!boy || !girl) return setError(t('match.fillBoth'))
    setBusy(true)
    setError('')
    try {
      setResult(await api.match(boy, girl, method))
    } catch (e) {
      setError((e as Error).message)
    } finally {
      setBusy(false)
    }
  }

  return (
    <div className="space-y-6">
      <div className="grid md:grid-cols-2 gap-6">
        <PersonInput label={t('match.boy')} onChange={setBoy} />
        <PersonInput label={t('match.girl')} onChange={setGirl} />
      </div>
      <div className="card flex flex-wrap items-center gap-4">
        <label className="label">{t('match.method')}</label>
        {([['ashtakoota', 'match.methodAshtakoota'], ['porutham', 'match.methodPorutham'], ['both', 'match.methodBoth']] as const).map(([v, l]) => (
          <label key={v} className="flex items-center gap-1 text-sm">
            <input type="radio" name="method" checked={method === v} onChange={() => setMethod(v)} /> {t(l)}
          </label>
        ))}
        <button className="btn ml-auto" onClick={run} disabled={busy}>{busy ? t('match.matching') : t('match.match')}</button>
      </div>
      {error && <p className="text-red-700">{error}</p>}

      {result && (
        <div className="space-y-6">
          <div className="card space-y-1">
            <StarSummary who={t('match.boy')} s={result.boy} />
            <StarSummary who={t('match.girl')} s={result.girl} />
            {result.manglik_note_code && <p className="text-sm font-medium">{t(`match.manglik.${result.manglik_note_code}`)}</p>}
          </div>
          <div className="grid md:grid-cols-2 gap-6">
            {result.ashtakoota && (
              <div className="card">
                <h3 className="font-semibold">{t('match.ashtakoota')}</h3>
                <p className="text-3xl font-bold text-orange-800 my-2">
                  {result.ashtakoota.total} <span className="text-base text-stone-500">/ {result.ashtakoota.max}</span>
                </p>
                <p className="font-medium mb-2">{tr(`verdict.${result.ashtakoota.verdict_code}`, result.ashtakoota.verdict)}</p>
                {result.ashtakoota.dosha_codes.map((d, i) => (
                  <p key={d} className="text-sm text-red-700">⚠ {tr(`dosha.${d}`, result.ashtakoota!.doshas[i])}</p>
                ))}
                <table className="data mt-3">
                  <thead><tr><th>{t('match.koota')}</th><th>{t('match.score')}</th><th>{t('match.max')}</th></tr></thead>
                  <tbody>
                    {result.ashtakoota.kootas.map((k) => (
                      <tr key={k.code} className={k.score === 0 ? 'text-red-700' : ''}>
                        <td>{tr(`koota.${k.code}`, k.name)}</td><td>{k.score}</td><td>{k.max}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
            {result.porutham && (
              <div className="card">
                <h3 className="font-semibold">{t('match.porutham')}</h3>
                <p className="text-3xl font-bold text-orange-800 my-2">
                  {result.porutham.matched} <span className="text-base text-stone-500">/ {result.porutham.total}</span>
                </p>
                <p className="font-medium mb-2">{tr(`verdict.${result.porutham.verdict_code}`, result.porutham.verdict)}</p>
                <p className="text-sm text-stone-600">{t(result.porutham.minimum_met ? 'match.minimumMet' : 'match.minimumNotMet')}</p>
                <ul className="grid grid-cols-2 gap-1 mt-3 text-sm">
                  {result.porutham.poruthams.map((p) => (
                    <li key={p.code} className={p.matched ? 'text-green-800' : 'text-red-700'}>
                      {p.matched ? '✓' : '✗'} {tr(`porutham.${p.code}`, p.name)}
                    </li>
                  ))}
                </ul>
              </div>
            )}
          </div>
          <p className="text-xs text-stone-500">{t('match.disclaimer')}</p>
        </div>
      )}
    </div>
  )
}
