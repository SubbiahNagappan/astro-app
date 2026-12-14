import { useI18n } from '../i18n'

// Fixed sign layout of the South Indian chart (sign index 0 = Aries), row by row; -1 = centre.
const LAYOUT = [
  [11, 0, 1, 2],
  [10, -1, -1, 3],
  [9, -1, -1, 4],
  [8, 7, 6, 5],
]

interface Props {
  grid: string[][] // occupants per sign index
  title: string
  retro?: Set<string>
}

export default function ChartSouth({ grid, title, retro }: Props) {
  const { t, term } = useI18n()
  return (
    <div className="grid grid-cols-4 grid-rows-4 aspect-square w-full max-w-sm border-2 border-orange-800 bg-amber-50 text-sm">
      {LAYOUT.flatMap((row, r) =>
        row.map((sign, c) => {
          if (sign === -1) {
            return r === 1 && c === 1 ? (
              <div key="centre" className="col-span-2 row-span-2 flex items-center justify-center font-semibold text-orange-900 border border-orange-300 bg-white">
                {title}
              </div>
            ) : null
          }
          const occupants = grid[sign] ?? []
          const isLagna = occupants.includes('Asc')
          return (
            <div key={sign} className={`relative border border-orange-300 p-1 ${isLagna ? 'bg-orange-100' : 'bg-white'}`}>
              <span className="absolute right-1 bottom-0.5 text-[10px] text-stone-400">{term.signShort(sign)}</span>
              <div className="flex flex-wrap gap-x-1 leading-tight">
                {occupants.map((p) => (
                  <span key={p} className={p === 'Asc' ? 'text-orange-700 font-bold' : 'font-medium'}>
                    {term.gridShort(p)}
                    {retro?.has(p) && <sup>{t('chart.retroShort')}</sup>}
                  </span>
                ))}
              </div>
            </div>
          )
        }),
      )}
    </div>
  )
}
