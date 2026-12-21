export interface Place {
  name: string
  latitude: number
  longitude: number
  timezone: string
}

export type Gender = 'male' | 'female'

/** Ayanamsas the backend accepts (app.models.Ayanamsa). */
export const AYANAMSAS = ['LAHIRI', 'RAMAN', 'KP', 'YUKTESHWAR'] as const
export type Ayanamsa = (typeof AYANAMSAS)[number]

export interface BirthInput {
  name?: string
  gender?: Gender
  date: string // YYYY-MM-DD
  time: string // HH:MM
  latitude: number
  longitude: number
  timezone: string
  place_name?: string
  ayanamsa?: Ayanamsa // default LAHIRI
}

/** KP lords of a longitude; indexes are 0 = Sun .. 8 = Ketu. */
export interface KpLords {
  star: string
  star_index: number
  sub: string
  sub_index: number
  sub_sub: string
  sub_sub_index: number
}

export interface PlanetPosition {
  name: string
  planet_index: number // 0 = Sun .. 8 = Ketu; -1 = Ascendant
  sign: string
  sign_index: number
  degree: number
  longitude: number
  nakshatra: string
  nakshatra_index: number
  pada: number
  house: number
  retrograde: boolean
  kp: KpLords
}

/** A point on the ecliptic (sidereal); sign_index 0 = Aries. */
export interface BhavaPoint {
  longitude: number
  sign: string
  sign_index: number
  degree: number
}

/** One Sripati Bhava Chalit house: sandhi -> madhya -> sandhi. */
export interface Bhava {
  number: number // 1..12
  start: BhavaPoint
  mid: BhavaPoint
  end: BhavaPoint
  planets: string[]
  planet_indexes: number[] // 0 = Sun .. 8 = Ketu
}

export interface DashaPeriod {
  lord: string
  lord_index: number
  start: string
  end: string
  antardashas: DashaPeriod[]
}

export interface Manglik {
  is_manglik: boolean
  cancelled: boolean
  code: 'none' | 'cancelled' | 'active'
  note: string
}

export interface NamedIndex {
  name: string
  number: number // 1-based
}

export interface BirthDetails {
  name: string
  gender: Gender | null
  date: string
  time: string // HH:MM:SS
  place_name: string
  latitude: number
  longitude: number
  timezone: string
  lagna: string
  lagna_index: number
  rasi: string
  rasi_index: number
  nakshatra: string
  nakshatra_index: number
  pada: number
  weekday: string
  weekday_index: number // civil, 0 = Sunday
  vedic_weekday: string
  vedic_weekday_index: number // sunrise to sunrise
  paksha: string
  paksha_index: number
  tithi: NamedIndex
  yoga: NamedIndex
  karana: NamedIndex
  sunrise: string // HH:MM:SS
  sunset: string
}

export interface ChartResponse {
  birth_details: BirthDetails
  ayanamsa: Ayanamsa
  ayanamsa_degrees: number // value at the birth instant
  utc_offset: number
  ascendant: PlanetPosition
  planets: PlanetPosition[]
  rasi: string[][]
  navamsa: string[][]
  navamsa_ascendant_sign: number
  bhavas: Bhava[]
  bhava_chart: string[][] // bhava n's occupants in the n-th sign from lagna
  dasha_balance: string
  dasha_balance_ymd: [number, number, number]
  current_dasha: string
  current_dasha_indexes: number[] // [maha lord, antara lord]
  dashas: DashaPeriod[]
  manglik: Manglik
}

export interface TimedElement {
  name: string
  number: number
  ends_at: string | null
}

export interface PanchangResponse {
  date: string
  place_name: string
  utc_offset: number
  vaara: string
  vaara_index: number
  paksha: string
  paksha_index: number
  tithi: TimedElement[]
  nakshatra: TimedElement[]
  yoga: TimedElement[]
  karana: TimedElement[]
  sunrise: string
  sunset: string
  moonrise: string | null
  moonset: string | null
  rahu_kalam: string[]
  yamagandam: string[]
  gulikai: string[]
  abhijit_muhurta: string[]
}

export interface MatchPerson {
  birth?: BirthInput
  nakshatra?: number
  pada?: number
}

export interface PersonStar {
  nakshatra: string
  nakshatra_index: number
  pada: number
  rasi: string
  rasi_index: number
  manglik: Manglik | null
}

export interface MatchResponse {
  boy: PersonStar
  girl: PersonStar
  ashtakoota: {
    kootas: { code: string; name: string; score: number; max: number }[]
    total: number
    max: number
    verdict: string
    verdict_code: string
    doshas: string[]
    dosha_codes: string[]
  } | null
  porutham: {
    poruthams: { code: string; name: string; matched: boolean }[]
    matched: number
    total: number
    minimum_met: boolean
    verdict: string
    verdict_code: string
  } | null
  manglik_note: string | null
  manglik_note_code: 'match' | 'mismatch' | null
}

export interface ChartPdfInput {
  birth: BirthInput
  level: 'basic' | 'detailed'
  style: 'south' | 'north'
  lang: 'en' | 'hi' | 'ta'
  /** Translated UI strings keyed like the i18n keys; the backend fills {var} placeholders itself. */
  labels: Record<string, string>
  /** Paid order token; required when payments are enabled. */
  token?: string
}

export type PdfLevel = ChartPdfInput['level']

export interface Pricing {
  enabled: boolean
  currency: 'INR'
  basic: number // paise
  detailed: number // paise
  key_id: string
  seller_name: string
}

export interface OrderCreateInput {
  birth: BirthInput
  level: PdfLevel
  email: string
  lang: ChartPdfInput['lang']
  style: ChartPdfInput['style']
  labels: Record<string, string>
  upgrade_of?: string // token of a paid basic order of the same chart
}

export interface OrderCreated {
  token: string
  rzp_order_id: string
  amount: number // paise
  currency: 'INR'
  key_id: string
}

export interface OrderInfo {
  token: string
  status: 'created' | 'paid' | 'failed' | 'expired'
  level: PdfLevel
  amount: number // paise
  birth: BirthInput
  email: string
  paid_at: string | null
  expires_at: string | null
}

async function send(path: string, init?: RequestInit): Promise<Response> {
  const res = await fetch(path, {
    ...init,
    headers: { 'Content-Type': 'application/json', ...(init?.headers ?? {}) },
  })
  if (!res.ok) {
    let msg = `${res.status} ${res.statusText}`
    try {
      const body = await res.json()
      msg = typeof body.detail === 'string' ? body.detail : JSON.stringify(body.detail)
    } catch { /* keep status text */ }
    throw new Error(msg)
  }
  return res
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  return (await send(path, init)).json() as Promise<T>
}

export const api = {
  searchPlaces: (q: string) => request<Place[]>(`/api/geo/search?q=${encodeURIComponent(q)}`),
  chart: (b: BirthInput) => request<ChartResponse>('/api/chart', { method: 'POST', body: JSON.stringify(b) }),
  chartPdf: async (body: ChartPdfInput) =>
    (await send('/api/chart/pdf', { method: 'POST', body: JSON.stringify(body) })).blob(),
  pricing: () => request<Pricing>('/api/pricing'),
  createOrder: (b: OrderCreateInput) =>
    request<OrderCreated>('/api/orders', { method: 'POST', body: JSON.stringify(b) }),
  verifyOrder: (rzp_order_id: string, rzp_payment_id: string, rzp_signature: string) =>
    request<OrderInfo>('/api/orders/verify', {
      method: 'POST', body: JSON.stringify({ rzp_order_id, rzp_payment_id, rzp_signature }),
    }),
  getOrder: (token: string) => request<OrderInfo>(`/api/orders/${encodeURIComponent(token)}`),
  panchang: (date: string, p: Place) =>
    request<PanchangResponse>(
      `/api/panchang?${new URLSearchParams({
        date, latitude: String(p.latitude), longitude: String(p.longitude),
        timezone: p.timezone, place_name: p.name,
      })}`,
    ),
  match: (boy: MatchPerson, girl: MatchPerson, method: 'ashtakoota' | 'porutham' | 'both') =>
    request<MatchResponse>('/api/match', { method: 'POST', body: JSON.stringify({ boy, girl, method }) }),
}

export const DEFAULT_PLACE: Place = {
  name: 'Chennai, Tamil Nadu, India', latitude: 13.08784, longitude: 80.27847, timezone: 'Asia/Kolkata',
}

/** Paise -> "₹99" (or "₹99.50"). */
export const fmtInr = (paise: number) =>
  `₹${(paise / 100).toLocaleString('en-IN', { maximumFractionDigits: paise % 100 ? 2 : 0, minimumFractionDigits: paise % 100 ? 2 : 0 })}`

export const fmtDate = (iso: string) => iso.slice(0, 10)
export const fmtLatLon = (lat: number, lon: number) =>
  `${Math.abs(lat).toFixed(4)}° ${lat >= 0 ? 'N' : 'S'}, ${Math.abs(lon).toFixed(4)}° ${lon >= 0 ? 'E' : 'W'}`
export const fmtDeg = (d: number) => {
  const deg = Math.floor(d)
  const min = Math.floor((d - deg) * 60)
  return `${deg}°${String(min).padStart(2, '0')}′`
}
