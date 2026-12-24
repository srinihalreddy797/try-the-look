import { useEffect, useState } from 'react'
import { formatPrice, getGarments, type Garment } from '../lib/api'

const TABS = [
  { value: 'top', label: 'Tops' },
  { value: 'bottom', label: 'Bottoms' },
  { value: 'dress', label: 'Dresses' },
]

type Props = { selected: Garment | null; onSelect: (g: Garment) => void }

export default function GarmentPicker({ selected, onSelect }: Props) {
  const [category, setCategory] = useState(selected?.category ?? 'top')
  const [garments, setGarments] = useState<Garment[] | null>(null)

  useEffect(() => {
    setGarments(null)
    getGarments({ category }).then(setGarments).catch(() => setGarments([]))
  }, [category])

  return (
    <div>
      <div className="flex gap-1 mb-4">
        {TABS.map((t) => (
          <button
            key={t.value}
            onClick={() => setCategory(t.value as Garment['category'])}
            className={`rounded-md px-3 py-1.5 text-xs uppercase tracking-[0.08em] ${category === t.value ? 'bg-ink text-paper' : 'hover:bg-line/60'}`}
          >
            {t.label}
          </button>
        ))}
      </div>
      <div className="grid grid-cols-3 sm:grid-cols-4 gap-3 max-h-[30rem] overflow-y-auto pr-1">
        {garments === null
          ? Array.from({ length: 8 }).map((_, i) => <div key={i} className="rounded-lg aspect-[3/4] bg-line/50 animate-pulse" />)
          : garments.map((g) => (
              <button
                key={g.id}
                onClick={() => onSelect(g)}
                aria-pressed={selected?.id === g.id}
                title={`${g.name} · ${formatPrice(g.price)}`}
                className={`rounded-lg aspect-[3/4] bg-white overflow-hidden outline-offset-2 ${
                  selected?.id === g.id ? 'outline-2 outline-ink' : 'hover:opacity-80'
                }`}
              >
                <img src={g.image_url} alt={g.name} loading="lazy" className="h-full w-full object-cover" />
              </button>
            ))}
      </div>
    </div>
  )
}
