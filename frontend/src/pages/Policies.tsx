import { useEffect, useState, type ReactNode } from 'react'
import { api, fmtInr, type Pricing } from '../api'

// Policy pages that Razorpay asks for before activating an account.
// TODO(owner): this is placeholder text. Replace the contact details and have the wording reviewed before going live.
const CONTACT_EMAIL = 'support@example.com'
const CONTACT_ADDRESS = 'Chennai, Tamil Nadu, India'

export type PolicyPage = 'terms' | 'privacy' | 'refunds' | 'contact'

function Prices() {
  const [p, setP] = useState<Pricing | null>(null)
  useEffect(() => {
    api.pricing().then(setP).catch(() => setP(null))
  }, [])
  if (!p) return null
  return (
    <ul className="list-disc pl-5">
      <li>Basic birth chart PDF: {fmtInr(p.basic)}</li>
      <li>Detailed birth chart PDF: {fmtInr(p.detailed)} (or {fmtInr(p.detailed - p.basic)} to upgrade from Basic)</li>
    </ul>
  )
}

const PAGES: Record<PolicyPage, { title: string; body: ReactNode }> = {
  terms: {
    title: 'Terms of Service',
    body: (
      <>
        <p>
          This site calculates Vedic astrology charts from the birth details you enter. Viewing the chart on screen is
          free. Downloadable PDF reports are paid:
        </p>
        <Prices />
        <p>
          Prices are in Indian Rupees. Payment is processed by Razorpay; we never see or store your card or UPI details.
          After payment, the PDF downloads immediately and is e-mailed to you, with a link to download it again for 30
          days.
        </p>
        <p>
          Astrological reports are provided for information and cultural interest only. They are not professional,
          medical, legal or financial advice. Results depend on the accuracy of the birth details you provide.
        </p>
      </>
    ),
  },
  privacy: {
    title: 'Privacy Policy',
    body: (
      <>
        <p>
          Birth details you enter are used only to calculate your chart. If you buy a PDF, we store your order: the
          birth details for that chart, your e-mail address, the amount and the Razorpay payment ID. We use your e-mail
          only to send the PDF and receipt.
        </p>
        <p>We do not sell or share your data, except with Razorpay to process payment and our e-mail provider to deliver it.</p>
        <p>To have your order data deleted, write to {CONTACT_EMAIL}.</p>
      </>
    ),
  },
  refunds: {
    title: 'Refund and Cancellation Policy',
    body: (
      <>
        <p>
          PDF reports are digital goods delivered immediately, so orders cannot be cancelled once paid. If you were
          charged but did not receive your PDF, or were charged twice, write to {CONTACT_EMAIL} with your order ID
          within 7 days and we will send the report or refund the payment to the original payment method within 7
          working days.
        </p>
        <p>Please check the birth details before paying; a paid report covers exactly the chart it was bought for.</p>
      </>
    ),
  },
  contact: {
    title: 'Contact Us',
    body: (
      <>
        <p>E-mail: {CONTACT_EMAIL}</p>
        <p>Address: {CONTACT_ADDRESS}</p>
        <p>Please include your order ID (from your receipt e-mail) for questions about a purchase.</p>
      </>
    ),
  },
}

export default function Policies({ page }: { page: PolicyPage }) {
  const { title, body } = PAGES[page]
  return (
    <article className="card max-w-2xl mx-auto space-y-3 text-sm leading-relaxed">
      <h2 className="text-xl font-semibold">{title}</h2>
      {body}
    </article>
  )
}
