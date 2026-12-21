// Paid PDF downloads: Razorpay Checkout, the purchases remembered in this browser, and saving a PDF blob.
import { api, type BirthInput, type OrderCreateInput, type OrderInfo, type PdfLevel } from './api'

// UI strings the server-rendered PDF needs (it fills the {var} placeholders itself).
export const PDF_LABEL_PREFIXES = ['app.title', 'chart.', 'form.name', 'form.male', 'form.female', 'ayanamsa.',
  'manglik.', 'varga.', 'panchang.tithi', 'panchang.yoga', 'panchang.karana', 'panchang.sunrise', 'panchang.sunset']

const CHECKOUT_SRC = 'https://checkout.razorpay.com/v1/checkout.js'
const PURCHASES_KEY = 'purchases'
const EMAIL_KEY = 'buyerEmail'

export class PaymentCancelled extends Error {}

interface RazorpayResponse {
  razorpay_order_id: string
  razorpay_payment_id: string
  razorpay_signature: string
}
interface RazorpayInstance {
  open(): void
}
declare global {
  interface Window {
    Razorpay?: new (options: Record<string, unknown>) => RazorpayInstance
  }
}

let loading: Promise<void> | null = null
export function loadRazorpay(): Promise<void> {
  if (window.Razorpay) return Promise.resolve()
  loading ??= new Promise<void>((resolve, reject) => {
    const s = document.createElement('script')
    s.src = CHECKOUT_SRC
    s.onload = () => resolve()
    s.onerror = () => {
      loading = null
      reject(new Error('Could not load the payment window. Check your connection and try again.'))
    }
    document.body.appendChild(s)
  })
  return loading
}

/** Create an order, take payment in Razorpay Checkout, verify it on the server and remember the purchase.
 *  Checkout lists UPI first (block titled `upiLabel`); cards, netbanking and wallets follow. */
export async function payFor(input: OrderCreateInput, sellerName: string, description: string,
  upiLabel = 'Pay using UPI'): Promise<OrderInfo> {
  const [, order] = await Promise.all([loadRazorpay(), api.createOrder(input)])
  const response = await new Promise<RazorpayResponse>((resolve, reject) => {
    const rzp = new window.Razorpay!({
      key: order.key_id,
      order_id: order.rzp_order_id,
      amount: order.amount,
      currency: order.currency,
      name: sellerName,
      description,
      prefill: { email: input.email, name: input.birth.name ?? '' },
      theme: { color: '#c2410c' },
      config: {
        display: {
          blocks: { upi: { name: upiLabel, instruments: [{ method: 'upi' }] } },
          sequence: ['block.upi'],
          preferences: { show_default_blocks: true },
        },
      },
      handler: resolve,
      modal: { ondismiss: () => reject(new PaymentCancelled('Payment cancelled')) },
    })
    rzp.open()
  })
  const info = await api.verifyOrder(response.razorpay_order_id, response.razorpay_payment_id, response.razorpay_signature)
  rememberPurchase(info)
  return info
}

// ---- purchases remembered in this browser, keyed by the chart's birth data ----

export interface Purchase {
  token: string
  level: PdfLevel
  expires_at: string | null
}

/** Mirrors the server's birth_hash fields, so a purchase is found again for the same chart. */
export const birthKey = (b: BirthInput) =>
  JSON.stringify([(b.name ?? '').trim(), b.gender ?? null, b.date, b.time.slice(0, 5),
    b.latitude.toFixed(4), b.longitude.toFixed(4), b.timezone, b.ayanamsa ?? 'LAHIRI'])

function readPurchases(): Record<string, Purchase> {
  try {
    return JSON.parse(localStorage.getItem(PURCHASES_KEY) ?? '{}') as Record<string, Purchase>
  } catch {
    return {}
  }
}

export function findPurchase(b: BirthInput): Purchase | null {
  const p = readPurchases()[birthKey(b)]
  if (!p || (p.expires_at && new Date(p.expires_at) < new Date())) return null
  return p
}

export function rememberPurchase(o: OrderInfo) {
  if (o.status !== 'paid') return
  const all = readPurchases()
  const key = birthKey(o.birth)
  if (all[key]?.level === 'detailed' && o.level === 'basic' && findPurchase(o.birth)) return
  all[key] = { token: o.token, level: o.level, expires_at: o.expires_at }
  localStorage.setItem(PURCHASES_KEY, JSON.stringify(all))
}

export function forgetPurchase(b: BirthInput) {
  const all = readPurchases()
  delete all[birthKey(b)]
  localStorage.setItem(PURCHASES_KEY, JSON.stringify(all))
}

export const covers = (p: Purchase | null, level: PdfLevel) => !!p && (p.level === 'detailed' || level === 'basic')

export const savedEmail = () => localStorage.getItem(EMAIL_KEY) ?? ''
export const saveEmail = (email: string) => localStorage.setItem(EMAIL_KEY, email)

/** Save a blob as a file download. */
export function saveBlob(blob: Blob, filename: string) {
  const url = URL.createObjectURL(blob)
  const a = document.createElement('a')
  a.href = url
  a.download = filename
  document.body.appendChild(a)
  a.click()
  a.remove()
  setTimeout(() => URL.revokeObjectURL(url), 1000)
}
