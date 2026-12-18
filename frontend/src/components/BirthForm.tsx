import { useEffect, useState, type FormEvent } from 'react'
import { AYANAMSAS, DEFAULT_PLACE, type Ayanamsa, type BirthInput, type Gender, type Place } from '../api'
import { useI18n } from '../i18n'
import PlaceSearch from './PlaceSearch'

interface Props {
  title?: string
  submitLabel?: string
  busy?: boolean
  /** Show the optional gender field (birth chart only). */
  withGender?: boolean
  /** Show the ayanamsa choice (birth chart only); the last choice is remembered. */
  withAyanamsa?: boolean
  onSubmit?: (b: BirthInput) => void
  /** Controlled mode (no submit button): report every change. */
  onChange?: (b: BirthInput | null) => void
}

const AYANAMSA_KEY = 'ayanamsa'
const savedAyanamsa = (): Ayanamsa => {
  const v = localStorage.getItem(AYANAMSA_KEY)
  return (AYANAMSAS as readonly string[]).includes(v ?? '') ? (v as Ayanamsa) : 'LAHIRI'
}

export default function BirthForm({ title, submitLabel, busy, withGender, withAyanamsa, onSubmit, onChange }: Props) {
  const { t } = useI18n()
  const [name, setName] = useState('')
  const [gender, setGender] = useState<Gender | ''>('')
  const [date, setDate] = useState(new Date().toISOString().slice(0, 10)) // YYYY-MM-DD
  const [time, setTime] = useState('06:00')
  const [place, setPlace] = useState<Place | null>(DEFAULT_PLACE)
  const [ayanamsa, setAyanamsa] = useState<Ayanamsa>(savedAyanamsa)

  const build = (n = name, d = date, t = time, p = place): BirthInput | null =>
    p && d && t
      ? { name: n, ...(withGender && gender ? { gender } : {}), ...(withAyanamsa ? { ayanamsa } : {}), date: d, time: t, latitude: p.latitude, longitude: p.longitude, timezone: p.timezone, place_name: p.name }
      : null

  const update = (patch: Partial<{ name: string; date: string; time: string; place: Place }>) => {
    const n = patch.name ?? name, d = patch.date ?? date, t = patch.time ?? time, p = patch.place ?? place
    if (patch.name !== undefined) setName(n)
    if (patch.date !== undefined) setDate(d)
    if (patch.time !== undefined) setTime(t)
    if (patch.place !== undefined) setPlace(p)
    onChange?.(build(n, d, t, p))
  }

  // Report the pre-filled defaults once so controlled parents start with a valid value.
  // eslint-disable-next-line react-hooks/exhaustive-deps
  useEffect(() => onChange?.(build()), [])

  const submit = (e: FormEvent) => {
    e.preventDefault()
    const b = build()
    if (b) onSubmit?.(b)
  }

  return (
    <form onSubmit={submit} className="space-y-3">
      {title && <h3 className="font-semibold text-lg">{title}</h3>}
      <div>
        <label className="label">{t('form.name')}</label>
        <input className="input" value={name} onChange={(e) => update({ name: e.target.value })} placeholder={t('form.optional')} />
      </div>
      {withGender && (
        <div>
          <label className="label">{t('form.gender')}</label>
          <select className="input" value={gender} onChange={(e) => setGender(e.target.value as Gender | '')}>
            <option value="">{t('form.optional')}</option>
            <option value="male">{t('form.male')}</option>
            <option value="female">{t('form.female')}</option>
          </select>
        </div>
      )}
      <div className="grid grid-cols-2 gap-3">
        <div>
          <label className="label">{t('form.dob')}</label>
          <input type="date" className="input" required value={date} onChange={(e) => update({ date: e.target.value })} />
        </div>
        <div>
          <label className="label">{t('form.tob')}</label>
          <input type="time" step="60" className="input" required value={time} onChange={(e) => update({ time: e.target.value })} />
        </div>
      </div>
      <div>
        <label className="label">{t('form.pob')}</label>
        <PlaceSearch value={place} onChange={(p) => update({ place: p })} />
      </div>
      {withAyanamsa && (
        <div>
          <label className="label">{t('form.ayanamsa')}</label>
          <select
            className="input"
            value={ayanamsa}
            onChange={(e) => {
              const a = e.target.value as Ayanamsa
              setAyanamsa(a)
              localStorage.setItem(AYANAMSA_KEY, a)
            }}
          >
            {AYANAMSAS.map((a) => <option key={a} value={a}>{t(`ayanamsa.${a}`)}</option>)}
          </select>
        </div>
      )}
      {onSubmit && (
        <button className="btn w-full" disabled={busy || !place}>
          {busy ? t('form.calculating') : (submitLabel ?? t('form.calculate'))}
        </button>
      )}
    </form>
  )
}
