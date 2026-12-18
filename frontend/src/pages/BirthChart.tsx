import { useMemo, useState } from 'react'
import { api, fmtDate, fmtDeg, fmtLatLon, type BirthInput, type ChartResponse } from '../api'
import BirthForm from '../components/BirthForm'
import ChartNorth from '../components/ChartNorth'
import ChartSouth from '../components/ChartSouth'
import { useI18n } from '../i18n'

export default function BirthChart() {
  const { t, term, fmtLongDate } = useI18n()
  const [chart, setChart] = useState<ChartResponse | null>(null)
  const [who, setWho] = useState<BirthInput | null>(null)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const [style, setStyle] = useState<'south' | 'north'>('south')
  const [openMaha, setOpenMaha] = useState<number | null>(null)

  const retro = useMemo(() => new Set(chart?.planets.filter((p) => p.retrograde).map((p) => p.name)), [chart])

  const calculate = async (b: BirthInput) => {
    setBusy(true)
    setError('')
    try {
      const c = await api.chart(b)
      setChart(c)
      setWho(b)
      setOpenMaha(c.current_dasha_indexes[0] ?? null)
    } catch (e) {
      setError((e as Error).message)
    } finally {
      setBusy(false)
    }
  }

  const bd = chart?.birth_details
  const details: [string, string][] = bd ? [
    [t('form.name'), bd.name || '—'],
    [t('chart.dateTime'), `${fmtLongDate(bd.date)}, ${bd.time.slice(0, 5)}`],
    [t('chart.gender'), bd.gender ? t(bd.gender === 'male' ? 'form.male' : 'form.female') : '—'],
    [t('chart.lagna'), term.sign(bd.lagna_index)],
    [t('chart.moonRasi'), term.sign(bd.rasi_index)],
    [t('chart.star'), t('chart.starPada', { star: term.nakshatra(bd.nakshatra_index), pada: bd.pada })],
    [`${t('chart.day')} · ${t('chart.dayVedic')}`, term.day(bd.vedic_weekday_index)],
    [`${t('chart.day')} · ${t('chart.dayCivil')}`, term.day(bd.weekday_index)],
    [t('panchang.tithi'), `${term.paksha(bd.paksha_index)} ${term.tithi(bd.tithi.number)}`],
    [t('panchang.yoga'), term.yoga(bd.yoga.number)],
    [t('panchang.karana'), term.karana(bd.karana.number)],
    [t('chart.placeCoords'), `${bd.place_name} (${fmtLatLon(bd.latitude, bd.longitude)})`],
    [t('panchang.sunrise'), bd.sunrise.slice(0, 5)],
    [t('panchang.sunset'), bd.sunset.slice(0, 5)],
  ] : []

  const cur = chart?.current_dasha_indexes ?? []
  const balance = chart?.dasha_balance_ymd ?? [0, 0, 0]

  // Uses the browser's print dialog ("Save as PDF"): text stays selectable and
  // Hindi/Tamil shaping is handled by the browser, which JS PDF libraries can't do.
  const downloadPdf = () => {
    const prev = document.title
    document.title = `${who?.name || t('chart.defaultTitle')} - ${who?.date ?? ''}`.trim()
    window.addEventListener('afterprint', () => { document.title = prev }, { once: true })
    window.print()
  }

  const renderChart = (grid: string[][], asc: number, title: string) =>
    style === 'south'
      ? <ChartSouth grid={grid} title={title} retro={retro} />
      : <ChartNorth grid={grid} ascSign={asc} title={title} retro={retro} />

  return (
    <div className="grid lg:grid-cols-[320px_1fr] gap-6 print:block">
      <div className="card h-fit print:hidden">
        <BirthForm title={t('chart.birthDetails')} onSubmit={calculate} busy={busy} withGender withAyanamsa />
        {error && <p className="text-red-700 text-sm mt-3">{error}</p>}
      </div>

      {!chart || !bd ? (
        <div className="card text-stone-500 print:hidden">{t('chart.empty')}</div>
      ) : (
        <div className="space-y-6">
          <div className="card">
            <div className="flex flex-wrap items-center justify-between gap-2 mb-4">
              <div>
                <h2 className="text-xl font-semibold">{bd.name || t('chart.defaultTitle')}</h2>
                <p className="text-sm text-stone-500">
                  UTC{chart.utc_offset >= 0 ? '+' : ''}{chart.utc_offset} · {t('chart.ayanamsa', { name: t(`ayanamsa.${chart.ayanamsa}`), value: fmtDeg(chart.ayanamsa_degrees) })}
                </p>
              </div>
              <div className="flex items-center gap-2 print:hidden">
                <div className="flex rounded-lg border border-stone-300 overflow-hidden text-sm">
                  {(['south', 'north'] as const).map((s) => (
                    <button key={s} onClick={() => setStyle(s)} className={`px-3 py-1 ${style === s ? 'bg-orange-700 text-white' : 'bg-white'}`}>
                      {t(s === 'south' ? 'chart.south' : 'chart.north')}
                    </button>
                  ))}
                </div>
                <button onClick={downloadPdf} className="btn !py-1 text-sm">{t('chart.downloadPdf')}</button>
              </div>
            </div>
            <dl className="grid sm:grid-cols-2 print:grid-cols-2 gap-x-6 text-sm">
              {details.map(([label, value]) => (
                <div key={label} className="flex justify-between gap-4 py-1.5 border-b border-stone-100">
                  <dt className="text-stone-500">{label}</dt>
                  <dd className="font-medium text-right">{value}</dd>
                </div>
              ))}
            </dl>
            {bd.vedic_weekday_index !== bd.weekday_index && <p className="mt-3 text-xs text-stone-500">{t('chart.dayNote')}</p>}
            <p className="mt-1 text-xs text-stone-500">{t('chart.instantNote')}</p>
          </div>

          <div className="card">
            <div className="grid md:grid-cols-2 print:grid-cols-2 gap-6 justify-items-center">
              <div className="w-full flex flex-col items-center gap-1">
                {renderChart(chart.rasi, chart.ascendant.sign_index, t('chart.rasi'))}
                <span className="text-sm text-stone-500">{t('chart.rasi')}</span>
              </div>
              <div className="w-full flex flex-col items-center gap-1">
                {renderChart(chart.navamsa, chart.navamsa_ascendant_sign, t('chart.navamsa'))}
                <span className="text-sm text-stone-500">{t('chart.navamsa')}</span>
              </div>
            </div>
            <p className={`mt-4 text-sm ${chart.manglik.is_manglik && !chart.manglik.cancelled ? 'text-red-700' : 'text-stone-600'}`}>
              <b>{t('chart.manglik')}:</b> {t(`manglik.${chart.manglik.code}`)}
            </p>
          </div>

          <div className="card overflow-x-auto">
            <h3 className="font-semibold mb-2">{t('chart.positions')}</h3>
            <table className="data">
              <thead>
                <tr>
                  <th>{t('chart.planet')}</th><th>{t('chart.sign')}</th><th>{t('chart.degree')}</th>
                  <th>{t('chart.nakshatra')}</th><th>{t('chart.pada')}</th><th>{t('chart.house')}</th>
                </tr>
              </thead>
              <tbody>
                {[chart.ascendant, ...chart.planets].map((p) => (
                  <tr key={p.name}>
                    <td className="font-medium">
                      {p.planet_index < 0 ? t('chart.ascendant') : term.planet(p.planet_index)}
                      {p.retrograde && <span className="text-red-700 text-xs"> ({t('chart.retroShort')})</span>}
                    </td>
                    <td>{term.sign(p.sign_index)}</td>
                    <td>{fmtDeg(p.degree)}</td>
                    <td>{term.nakshatra(p.nakshatra_index)}</td>
                    <td>{p.pada}</td>
                    <td>{p.house}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          <div className="card">
            <h3 className="font-semibold">{t('chart.vimshottari')}</h3>
            <p className="text-sm text-stone-500 mb-3">
              {t('chart.balance', { balance: t('chart.ymd', { y: balance[0], m: balance[1], d: balance[2] }) })}
              {cur.length === 2 && (
                <> · {t('chart.running')}: <b className="text-orange-800">{term.planet(cur[0])} / {term.planet(cur[1])}</b></>
              )}
            </p>
            <div className="space-y-1">
              {chart.dashas.map((d) => {
                const current = d.lord_index === cur[0]
                return (
                  <div key={d.lord + d.start}>
                    <button
                      onClick={() => setOpenMaha(openMaha === d.lord_index ? null : d.lord_index)}
                      className={`w-full flex justify-between px-3 py-2 rounded-lg text-left ${current ? 'bg-orange-100 font-semibold' : 'hover:bg-amber-50'}`}
                    >
                      <span><span className="print:hidden">{openMaha === d.lord_index ? '▾' : '▸'} </span>{t('chart.mahadasha', { lord: term.planet(d.lord_index) })}</span>
                      <span className="text-sm">{fmtDate(d.start)} → {fmtDate(d.end)}</span>
                    </button>
                    {/* Collapsed antardashas are hidden on screen but always printed. */}
                    <div className={`${openMaha === d.lord_index ? 'grid' : 'hidden print:grid'} ml-6 my-1 sm:grid-cols-3 print:grid-cols-3 gap-1 text-sm break-inside-avoid`}>
                        {d.antardashas.map((a) => {
                          const running = current && a.lord_index === cur[1]
                          return (
                            <div key={a.start} className={`px-2 py-1 rounded ${running ? 'bg-orange-700 text-white' : 'bg-stone-50'}`}>
                              {term.planet(d.lord_index)}/{term.planet(a.lord_index)}: {fmtDate(a.start)} → {fmtDate(a.end)}
                            </div>
                          )
                        })}
                    </div>
                  </div>
                )
              })}
            </div>
          </div>
        </div>
      )}
    </div>
  )
}
