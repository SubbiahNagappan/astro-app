import { useCallback, useEffect, useState } from 'react'
import { api, DEFAULT_PLACE, type PanchangResponse, type Place, type TimedElement } from '../api'
import PlaceSearch from '../components/PlaceSearch'
import { useI18n } from '../i18n'

const today = () => {
  const d = new Date()
  return new Date(d.getTime() - d.getTimezoneOffset() * 60000).toISOString().slice(0, 10)
}

const loadPlace = (): Place => {
  try {
    return JSON.parse(localStorage.getItem('panchangPlace') ?? '') as Place
  } catch {
    return DEFAULT_PLACE
  }
}

function Limb({ label, items, name }: { label: string; items: TimedElement[]; name: (n: number) => string }) {
  const { t, fmtDateTime } = useI18n()
  return (
    <div className="py-2 border-b border-stone-100 last:border-0">
      <div className="text-sm text-stone-500">{label}</div>
      {items.map((e, i) => (
        <div key={i} className={i === 0 ? 'font-semibold text-lg' : 'text-sm text-stone-600'}>
          {name(e.number)}{' '}
          <span className="text-sm font-normal text-stone-500">{t('panchang.upto', { time: fmtDateTime(e.ends_at) })}</span>
        </div>
      ))}
    </div>
  )
}

export default function Panchang() {
  const { t, term, fmtLongDate } = useI18n()
  const [date, setDate] = useState(today())
  const [place, setPlace] = useState<Place>(loadPlace)
  const [data, setData] = useState<PanchangResponse | null>(null)
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)

  const load = useCallback(async () => {
    setBusy(true)
    setError('')
    try {
      setData(await api.panchang(date, place))
    } catch (e) {
      setError((e as Error).message)
    } finally {
      setBusy(false)
    }
  }, [date, place])

  useEffect(() => { load() }, [load])

  const choosePlace = (p: Place) => {
    setPlace(p)
    localStorage.setItem('panchangPlace', JSON.stringify(p))
  }

  const useMyLocation = () =>
    navigator.geolocation.getCurrentPosition(
      (pos) => choosePlace({
        name: t('panchang.myLocation'),
        latitude: pos.coords.latitude,
        longitude: pos.coords.longitude,
        timezone: Intl.DateTimeFormat().resolvedOptions().timeZone,
      }),
      () => setError(t('panchang.locationDenied')),
    )

  const shift = (days: number) => {
    const d = new Date(date + 'T12:00:00')
    d.setDate(d.getDate() + days)
    setDate(d.toISOString().slice(0, 10))
  }

  return (
    <div className="space-y-6">
      <div className="card grid md:grid-cols-[auto_1fr_auto] gap-4 items-end">
        <div>
          <label className="label">{t('panchang.date')}</label>
          <div className="flex gap-1">
            <button className="px-2 rounded-lg border border-stone-300 bg-white" onClick={() => shift(-1)}>‹</button>
            <input type="date" className="input" value={date} onChange={(e) => e.target.value && setDate(e.target.value)} />
            <button className="px-2 rounded-lg border border-stone-300 bg-white" onClick={() => shift(1)}>›</button>
          </div>
        </div>
        <div>
          <label className="label">{t('panchang.place')}</label>
          <PlaceSearch value={place} onChange={choosePlace} />
        </div>
        <button className="btn" onClick={useMyLocation}>{t('panchang.useMyLocation')}</button>
      </div>

      {error && <p className="text-red-700">{error}</p>}
      {busy && !data && <p className="text-stone-500">{t('common.loading')}</p>}

      {data && (
        <div className={`grid md:grid-cols-2 gap-6 ${busy ? 'opacity-60' : ''}`}>
          <div className="card">
            <h2 className="text-xl font-semibold">{term.day(data.vaara_index)}, {fmtLongDate(data.date)}</h2>
            <p className="text-sm text-stone-500 mb-2">{term.paksha(data.paksha_index)} · {data.place_name}</p>
            <Limb label={t('panchang.tithi')} items={data.tithi} name={term.tithi} />
            <Limb label={t('panchang.nakshatra')} items={data.nakshatra} name={term.nakshatra} />
            <Limb label={t('panchang.yoga')} items={data.yoga} name={term.yoga} />
            <Limb label={t('panchang.karana')} items={data.karana} name={term.karana} />
          </div>
          <div className="card">
            <h3 className="font-semibold mb-2">{t('panchang.timings')}</h3>
            <table className="data">
              <tbody>
                <tr><td>{t('panchang.sunrise')}</td><td>{data.sunrise}</td></tr>
                <tr><td>{t('panchang.sunset')}</td><td>{data.sunset}</td></tr>
                <tr><td>{t('panchang.moonrise')}</td><td>{data.moonrise ?? '—'}</td></tr>
                <tr><td>{t('panchang.moonset')}</td><td>{data.moonset ?? '—'}</td></tr>
                <tr className="text-red-800"><td>{t('panchang.rahuKalam')}</td><td>{data.rahu_kalam.join(' – ')}</td></tr>
                <tr className="text-red-800"><td>{t('panchang.yamagandam')}</td><td>{data.yamagandam.join(' – ')}</td></tr>
                <tr className="text-red-800"><td>{t('panchang.gulikai')}</td><td>{data.gulikai.join(' – ')}</td></tr>
                <tr className="text-green-800"><td>{t('panchang.abhijit')}</td><td>{data.abhijit_muhurta.join(' – ')}</td></tr>
              </tbody>
            </table>
            <p className="text-xs text-stone-500 mt-3">
              {t('panchang.sunriseNote')}
            </p>
          </div>
        </div>
      )}
    </div>
  )
}
