import { useState, type FormEvent } from 'react'
import { fmtInr, type PdfLevel } from '../api'
import { useI18n } from '../i18n'
import { savedEmail } from '../payments'

interface Props {
  level: PdfLevel
  amount: number // paise
  upgrade: boolean
  busy: boolean
  error: string
  onPay: (email: string) => void
  onClose: () => void
}

export default function BuyDialog({ level, amount, upgrade, busy, error, onPay, onClose }: Props) {
  const { t } = useI18n()
  const [email, setEmail] = useState(savedEmail)

  const submit = (e: FormEvent) => {
    e.preventDefault()
    onPay(email.trim())
  }

  return (
    <div className="fixed inset-0 z-50 bg-black/40 flex items-center justify-center p-4" onClick={busy ? undefined : onClose}>
      <form
        role="dialog"
        aria-modal="true"
        aria-labelledby="buy-title"
        className="card w-full max-w-sm space-y-4"
        onClick={(e) => e.stopPropagation()}
        onSubmit={submit}
      >
        <div>
          <h2 id="buy-title" className="text-lg font-semibold">
            {t(level === 'basic' ? 'pay.titleBasic' : upgrade ? 'pay.titleUpgrade' : 'pay.titleDetailed')}
          </h2>
          <p className="text-sm text-stone-600 mt-1">
            {t(level === 'basic' ? 'pay.descBasic' : 'pay.descDetailed')}
          </p>
        </div>
        <p className="text-2xl font-semibold text-orange-800">{fmtInr(amount)}</p>
        <label className="block space-y-1">
          <span className="label">{t('pay.email')}</span>
          <input
            type="email"
            required
            autoFocus
            className="input"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            placeholder="you@example.com"
          />
          <span className="block text-xs text-stone-500">{t('pay.emailNote')}</span>
        </label>
        {error && <p className="text-red-700 text-sm">{error}</p>}
        <div className="flex justify-end gap-2">
          <button type="button" onClick={onClose} disabled={busy} className="px-4 py-2 rounded-lg border border-stone-300 bg-white disabled:opacity-50">
            {t('pay.cancel')}
          </button>
          <button type="submit" disabled={busy} className="btn">
            {busy ? t('pay.processing') : t('pay.payNow', { amount: fmtInr(amount) })}
          </button>
        </div>
        <p className="text-xs text-stone-500">{t('pay.secure')}</p>
      </form>
    </div>
  )
}
