import { useI18n } from '../i18n'

// North Indian chart: houses are fixed, signs rotate. Label anchor per house 1..12 on a 400x400 canvas.
const HOUSE_CENTRES: [number, number][] = [
  [200, 105], [100, 45], [45, 100], [105, 200], [45, 300], [100, 355],
  [200, 295], [300, 355], [355, 300], [295, 200], [355, 100], [300, 45],
]
// Where the sign number sits in each house (towards the inner corner).
const SIGN_POS: [number, number][] = [
  [200, 175], [100, 85], [85, 100], [175, 200], [85, 300], [100, 318],
  [200, 228], [300, 318], [318, 300], [228, 200], [318, 100], [300, 85],
]

interface Props {
  grid: string[][] // occupants per sign index
  ascSign: number
  title: string
  retro?: Set<string>
}

export default function ChartNorth({ grid, ascSign, title, retro }: Props) {
  const { t, term } = useI18n()
  return (
    <svg viewBox="0 0 400 400" className="w-full max-w-sm border-2 border-orange-800 bg-white">
      <title>{title}</title>
      <g stroke="#c2410c" strokeWidth="1.5" fill="none">
        <rect x="0" y="0" width="400" height="400" />
        <line x1="0" y1="0" x2="400" y2="400" />
        <line x1="400" y1="0" x2="0" y2="400" />
        <polygon points="200,0 400,200 200,400 0,200" />
      </g>
      {HOUSE_CENTRES.map(([x, y], h) => {
        const sign = (ascSign + h) % 12
        const occupants = (grid[sign] ?? []).filter((p) => p !== 'Asc')
        const [sx, sy] = SIGN_POS[h]
        return (
          <g key={h}>
            <text x={sx} y={sy} textAnchor="middle" fontSize="12" fill="#a8a29e">{sign + 1}</text>
            {h === 0 && <text x={x} y={y - 30} textAnchor="middle" fontSize="13" fontWeight="bold" fill="#c2410c">{t('chart.lagnaShort')}</text>}
            {occupants.map((p, i) => (
              <text key={p} x={x} y={y - ((occupants.length - 1) * 8) + i * 16} textAnchor="middle" fontSize="14" fontWeight="600" fill="#292524">
                {term.gridShort(p)}
                {retro?.has(p) && <tspan fontSize="9" dy="-5">{t('chart.retroShort')}</tspan>}
              </text>
            ))}
          </g>
        )
      })}
    </svg>
  )
}
