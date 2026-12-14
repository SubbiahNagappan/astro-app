import { useEffect, useState, type FormEvent } from 'react'
import { DEFAULT_PLACE, type BirthInput, type Place } from '../api'
import { useI18n } from '../i18n'
import PlaceSearch from './PlaceSearch'

interface Props {
  title?: string
  submitLabel?: string
  busy?: boolean
  onSubmit?: (b: BirthInput) => void
  /** Controlled mode (no submit button): report every change. */
  onChange?: (b: BirthInput | null) => void
}

export default function BirthForm({ title, submitLabel, busy, onSubmit, onChange }: Props) {
  const { t } = useI18n()
  const [name, setName] = useState('')
  const [date, setDate] = useState('1990-01-01')
  const [time, setTime] = useState('06:00')
  const [place, setPlace] = useState<Place | null>(DEFAULT_PLACE)

  const build = (n = name, d = date, t = time, p = place): BirthInput | null =>
    p && d && t
      ? { name: n, date: d, time: t, latitude: p.latitude, longitude: p.longitude, timezone: p.timezone, place_name: p.name }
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
      {onSubmit && (
        <button className="btn w-full" disabled={busy || !place}>
          {busy ? t('form.calculating') : (submitLabel ?? t('form.calculate'))}
        </button>
      )}
    </form>
  )
}
