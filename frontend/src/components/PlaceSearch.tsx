import { useRef, useState } from 'react'
import { api, type Place } from '../api'
import { useI18n } from '../i18n'

interface Props {
  value: Place | null
  onChange: (p: Place) => void
}

export default function PlaceSearch({ value, onChange }: Props) {
  const { t } = useI18n()
  const [text, setText] = useState(value?.name ?? '')
  const [results, setResults] = useState<Place[]>([])
  const [open, setOpen] = useState(false)
  const timer = useRef<number | undefined>(undefined)

  // Show the newly chosen place's name when the parent changes it (render-time sync, no effect).
  const [shown, setShown] = useState(value)
  if (shown !== value) {
    setShown(value)
    setText(value?.name ?? '')
  }

  const search = (q: string) => {
    setText(q)
    window.clearTimeout(timer.current)
    if (q.trim().length < 2) return setResults([])
    timer.current = window.setTimeout(async () => {
      try {
        setResults(await api.searchPlaces(q))
        setOpen(true)
      } catch {
        setResults([])
      }
    }, 250)
  }

  return (
    <div className="relative">
      <input
        className="input"
        placeholder={t('place.placeholder')}
        value={text}
        onChange={(e) => search(e.target.value)}
        onFocus={() => results.length && setOpen(true)}
        onBlur={() => setTimeout(() => setOpen(false), 150)}
      />
      {open && results.length > 0 && (
        <ul className="absolute z-10 mt-1 w-full bg-white border border-stone-200 rounded-lg shadow-lg max-h-64 overflow-auto">
          {results.map((p) => (
            <li key={`${p.name}-${p.latitude}`}>
              <button
                type="button"
                className="w-full text-left px-3 py-2 hover:bg-amber-50"
                onMouseDown={() => {
                  onChange(p)
                  setOpen(false)
                }}
              >
                {p.name}
                <span className="block text-xs text-stone-500">
                  {p.latitude.toFixed(2)}, {p.longitude.toFixed(2)} · {p.timezone}
                </span>
              </button>
            </li>
          ))}
        </ul>
      )}
      {value && (
        <p className="text-xs text-stone-500 mt-1">
          {value.latitude.toFixed(4)}, {value.longitude.toFixed(4)} · {value.timezone}
        </p>
      )}
    </div>
  )
}
