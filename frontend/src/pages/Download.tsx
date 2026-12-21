import { useEffect, useState } from 'react'
import { useParams } from 'react-router-dom'
import { api, fmtInr, type OrderInfo, type PdfLevel } from '../api'
import { useI18n } from '../i18n'
import { PDF_LABEL_PREFIXES, rememberPurchase, saveBlob } from '../payments'

/** Re-download page for a paid order: the link in the order e-mail. */
export default function Download() {
  const { token = '' } = useParams()
  const { lang, t, fmtLongDate, rawStrings } = useI18n()
  const [order, setOrder] = useState<OrderInfo | null>(null)
  const [error, setError] = useState('')
  const [style, setStyle] = useState<'south' | 'north'>('south')
  const [busy, setBusy] = useState<PdfLevel | null>(null)

  useEffect(() => {
    api.getOrder(token)
      .then((o) => {
        setOrder(o)
        rememberPurchase(o) // so the birth chart page recognises this chart as paid for
      })
      .catch((e: Error) => setError(e.message))
  }, [token])

  const download = async (level: PdfLevel) => {
    if (!order) return
    setBusy(level)
    setError('')
    try {
      const blob = await api.chartPdf({
        birth: order.birth, level, style, lang, labels: rawStrings(PDF_LABEL_PREFIXES), token,
      })
      saveBlob(blob, `${order.birth.name || t('chart.defaultTitle')} - ${order.birth.date} - ${level}.pdf`)
    } catch (e) {
      setError((e as Error).message)
    } finally {
      setBusy(null)
    }
  }

  if (!order) {
    return <div className="card max-w-lg mx-auto">{error ? <p className="text-red-700">{error}</p> : t('common.loading')}</div>
  }

  const b = order.birth
  const levels: PdfLevel[] = order.level === 'detailed' ? ['basic', 'detailed'] : ['basic']
  const rows: [string, string][] = [
    [t('pay.orderId'), order.token],
    [t('form.name'), b.name || '—'],
    [t('chart.dateTime'), `${fmtLongDate(b.date)}, ${b.time.slice(0, 5)}`],
    [t('chart.placeCoords'), b.place_name || `${b.latitude}, ${b.longitude}`],
    [t('pay.report'), t(order.level === 'basic' ? 'pay.levelBasic' : 'pay.levelDetailed')],
    [t('pay.amount'), fmtInr(order.amount)],
  ]
  if (order.expires_at) rows.push([t('pay.validUntil'), fmtLongDate(order.expires_at.slice(0, 10))])

  return (
    <div className="card max-w-lg mx-auto space-y-4">
      <h2 className="text-xl font-semibold">{t('pay.downloadTitle')}</h2>
      <dl className="text-sm">
        {rows.map(([label, value]) => (
          <div key={label} className="flex justify-between gap-4 py-1.5 border-b border-stone-100">
            <dt className="text-stone-500">{label}</dt>
            <dd className="font-medium text-right break-all">{value}</dd>
          </div>
        ))}
      </dl>
      {order.status === 'paid' ? (
        <div className="flex flex-wrap items-center gap-2">
          <div className="flex rounded-lg border border-stone-300 overflow-hidden text-sm">
            {(['south', 'north'] as const).map((s) => (
              <button key={s} onClick={() => setStyle(s)} className={`px-3 py-1 ${style === s ? 'bg-orange-700 text-white' : 'bg-white'}`}>
                {t(s === 'south' ? 'chart.south' : 'chart.north')}
              </button>
            ))}
          </div>
          {levels.map((level) => (
            <button key={level} onClick={() => download(level)} disabled={busy !== null} className="btn !py-1 text-sm">
              {busy === level ? t('chart.downloading') : t(level === 'basic' ? 'chart.downloadBasic' : 'chart.downloadDetailed')}
            </button>
          ))}
        </div>
      ) : (
        <p className="text-red-700 text-sm">{t(order.status === 'expired' ? 'pay.expired' : 'pay.notPaid')}</p>
      )}
      {error && <p className="text-red-700 text-sm">{error}</p>}
    </div>
  )
}
