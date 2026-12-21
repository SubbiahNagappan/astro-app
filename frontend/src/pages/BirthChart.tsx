import { useEffect, useMemo, useState } from 'react'
import { api, fmtDeg, fmtInr, fmtLatLon, type BirthInput, type ChartResponse, type PdfLevel, type Pricing } from '../api'
import BirthForm from '../components/BirthForm'
import BuyDialog from '../components/BuyDialog'
import ChartNorth from '../components/ChartNorth'
import ChartSouth from '../components/ChartSouth'
import { useI18n } from '../i18n'
import {
  PDF_LABEL_PREFIXES, PaymentCancelled, covers, findPurchase, forgetPurchase, payFor, saveBlob, saveEmail, type Purchase,
} from '../payments'

// PDF downloads (and payments) are hidden for the free-preview launch; set to true to bring them back.
const SHOW_PDF_DOWNLOADS = false

export default function BirthChart() {
  const { lang, t, term, fmtLongDate, rawStrings } = useI18n()
  const [chart, setChart] = useState<ChartResponse | null>(null)
  const [who, setWho] = useState<BirthInput | null>(null)
  const [busy, setBusy] = useState(false)
  const [pdfBusy, setPdfBusy] = useState<PdfLevel | null>(null)
  const [error, setError] = useState('')
  const [style, setStyle] = useState<'south' | 'north'>('south')
  const [pricing, setPricing] = useState<Pricing | null>(null)
  const [purchase, setPurchase] = useState<Purchase | null>(null)
  const [buying, setBuying] = useState<PdfLevel | null>(null)
  const [payBusy, setPayBusy] = useState(false)
  const [payError, setPayError] = useState('')

  useEffect(() => {
    api.pricing().then(setPricing).catch(() => setPricing(null))
  }, [])

  const paid = !!pricing?.enabled

  const retro = useMemo(() => new Set(chart?.planets.filter((p) => p.retrograde).map((p) => p.name)), [chart])

  const calculate = async (b: BirthInput) => {
    setBusy(true)
    setError('')
    try {
      setChart(await api.chart(b))
      setWho(b)
      setPurchase(findPurchase(b))
    } catch (e) {
      setError((e as Error).message)
    } finally {
      setBusy(false)
    }
  }

  const downloadPdf = async (level: PdfLevel, token?: string) => {
    if (!who) return
    setPdfBusy(level)
    setError('')
    try {
      const blob = await api.chartPdf({ birth: who, level, style, lang, labels: rawStrings(PDF_LABEL_PREFIXES), token })
      saveBlob(blob, `${who.name || t('chart.defaultTitle')} - ${who.date} - ${level}.pdf`)
    } catch (e) {
      setError((e as Error).message)
      if (token) {
        // The remembered order may have expired: forget it so the buttons offer to buy again.
        const order = await api.getOrder(token).catch(() => null)
        if (order?.status !== 'paid') {
          forgetPurchase(who)
          setPurchase(null)
        }
      }
    } finally {
      setPdfBusy(null)
    }
  }

  const upgrading = purchase?.level === 'basic'
  const priceOf = (level: PdfLevel) =>
    !pricing ? 0 : level === 'basic' ? pricing.basic : upgrading ? pricing.detailed - pricing.basic : pricing.detailed

  const onPdfClick = (level: PdfLevel) => {
    if (!paid) return downloadPdf(level)
    if (covers(purchase, level)) return downloadPdf(level, purchase!.token)
    setPayError('')
    setBuying(level)
  }

  const pay = async (email: string) => {
    if (!who || !buying || !pricing) return
    const level = buying
    setPayBusy(true)
    setPayError('')
    saveEmail(email)
    try {
      const order = await payFor(
        {
          birth: who, level, email, lang, style, labels: rawStrings(PDF_LABEL_PREFIXES),
          upgrade_of: level === 'detailed' && upgrading ? purchase!.token : undefined,
        },
        pricing.seller_name,
        t(level === 'basic' ? 'pay.titleBasic' : upgrading ? 'pay.titleUpgrade' : 'pay.titleDetailed'),
        t('pay.upiBlock'),
      )
      setPurchase(findPurchase(who))
      setBuying(null)
      await downloadPdf(level, order.token)
    } catch (e) {
      if (!(e instanceof PaymentCancelled)) setPayError((e as Error).message)
    } finally {
      setPayBusy(false)
    }
  }

  const pdfButtonLabel = (level: PdfLevel) => {
    if (pdfBusy === level) return t('chart.downloading')
    const download = t(level === 'basic' ? 'chart.downloadBasic' : 'chart.downloadDetailed')
    if (!paid || covers(purchase, level)) return download
    const price = fmtInr(priceOf(level))
    if (level === 'basic') return t('pay.buyBasic', { price })
    return t(upgrading ? 'pay.upgradeDetailed' : 'pay.buyDetailed', { price })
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

  const [by, bm, bdays] = chart?.dasha_balance_ymd ?? [0, 0, 0]
  const firstDasa = chart?.dashas[0]

  const renderChart = (grid: string[][], asc: number, title: string) =>
    style === 'south'
      ? <ChartSouth grid={grid} title={title} retro={retro} />
      : <ChartNorth grid={grid} ascSign={asc} title={title} retro={retro} />

  return (
    <div className="grid lg:grid-cols-[320px_1fr] gap-6">
      <div className="card h-fit">
        <BirthForm title={t('chart.birthDetails')} onSubmit={calculate} busy={busy} withGender withAyanamsa />
        {error && <p className="text-red-700 text-sm mt-3">{error}</p>}
      </div>

      {!chart || !bd ? (
        <div className="card text-stone-500">{t('chart.empty')}</div>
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
              <div className="flex flex-wrap items-center gap-2">
                <div className="flex rounded-lg border border-stone-300 overflow-hidden text-sm">
                  {(['south', 'north'] as const).map((s) => (
                    <button key={s} onClick={() => setStyle(s)} className={`px-3 py-1 ${style === s ? 'bg-orange-700 text-white' : 'bg-white'}`}>
                      {t(s === 'south' ? 'chart.south' : 'chart.north')}
                    </button>
                  ))}
                </div>
                {SHOW_PDF_DOWNLOADS && (['basic', 'detailed'] as const).map((level) => (
                  <button key={level} onClick={() => onPdfClick(level)} disabled={pdfBusy !== null} className="btn !py-1 text-sm disabled:opacity-60">
                    {pdfButtonLabel(level)}
                  </button>
                ))}
              </div>
            </div>
            <dl className="grid sm:grid-cols-2 gap-x-6 text-sm">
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
            <div className="grid md:grid-cols-2 gap-6 justify-items-center">
              <div className="w-full flex flex-col items-center gap-1">
                {renderChart(chart.rasi, chart.ascendant.sign_index, t('chart.rasi'))}
                <span className="text-sm text-stone-500">{t('chart.rasi')}</span>
              </div>
              <div className="w-full flex flex-col items-center gap-1">
                {renderChart(chart.navamsa, chart.navamsa_ascendant_sign, t('chart.navamsa'))}
                <span className="text-sm text-stone-500">{t('chart.navamsa')}</span>
              </div>
            </div>
            {firstDasa && (
              <p className="mt-4 text-center font-semibold text-orange-800">
                {t('chart.firstDasaBalance', {
                  lord: term.planet(firstDasa.lord_index),
                  balance: t('chart.ymd', { y: by, m: bm, d: bdays }),
                })}
              </p>
            )}
            <p className={`mt-2 text-center text-sm ${chart.manglik.is_manglik && !chart.manglik.cancelled ? 'text-red-700' : 'text-stone-600'}`}>
              <b>{t('chart.manglik')}:</b> {t(`manglik.${chart.manglik.code}`)}
            </p>
          </div>

          {SHOW_PDF_DOWNLOADS && paid && purchase && (
            <p className="text-xs text-stone-500 -mt-4">
              {t('pay.owned', { level: t(purchase.level === 'basic' ? 'pay.levelBasic' : 'pay.levelDetailed') })}
            </p>
          )}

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
        </div>
      )}
      {buying && pricing && (
        <BuyDialog
          level={buying}
          amount={priceOf(buying)}
          upgrade={buying === 'detailed' && upgrading}
          busy={payBusy}
          error={payError}
          onPay={pay}
          onClose={() => setBuying(null)}
        />
      )}
    </div>
  )
}
