import { useEffect, useRef, useState } from 'react'
import { formatPrice, getGarments, type Garment } from '../lib/api'

type Props = {
  category: Garment['category']
  selectedId: number | null
  onSelect: (g: Garment | null) => void
  allowNone?: boolean
}

/** A horizontal, scrollable row of garments of one category. */
export default function GarmentStrip({ category, selectedId, onSelect, allowNone }: Props) {
  const [items, setItems] = useState<Garment[] | null>(null)

  useEffect(() => {
    getGarments({ category }).then(setItems).catch(() => setItems([]))
  }, [category])

  // Scroll the row so the selected piece is visible (e.g. when the outfit came from a shared link).
  const row = useRef<HTMLDivElement>(null)
  useEffect(() => {
    const el = row.current?.querySelector<HTMLElement>('[aria-pressed="true"]')
    if (row.current && el) row.current.scrollLeft = el.offsetLeft - row.current.offsetLeft - 8
  }, [items, selectedId])

  const tile = 'shrink-0 w-24 rounded-lg aspect-[3/4] outline-offset-2'

  return (
    <div ref={row} className="flex gap-2.5 overflow-x-auto pb-2 pl-0.5 pt-0.5">
      {allowNone && (
        <button
          onClick={() => onSelect(null)}
          aria-pressed={selectedId === null}
          className={`${tile} border border-dashed border-muted/50 text-xs uppercase tracking-[0.08em] text-muted ${
            selectedId === null ? 'outline-2 outline-ink text-ink' : 'hover:border-ink'
          }`}
        >
          None
        </button>
      )}
      {items === null
        ? Array.from({ length: 6 }).map((_, i) => <div key={i} className={`${tile} bg-line/50 animate-pulse`} />)
        : items.map((g) => (
            <button
              key={g.id}
              onClick={() => onSelect(g)}
              aria-pressed={selectedId === g.id}
              title={`${g.name} · ${formatPrice(g.price)}`}
              className={`${tile} bg-white overflow-hidden ${selectedId === g.id ? 'outline-2 outline-ink' : 'hover:opacity-80'}`}
            >
              <img src={g.image_url} alt={g.name} loading="lazy" className="h-full w-full object-cover" />
            </button>
          ))}
    </div>
  )
}
