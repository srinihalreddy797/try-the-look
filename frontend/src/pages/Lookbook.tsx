import { useEffect, useState } from 'react'
import { useSearchParams } from 'react-router-dom'
import GarmentCard from '../components/GarmentCard'
import { formatPrice, getFilterOptions, getGarments, type FilterOptions, type Garment } from '../lib/api'
import { usePageTitle } from '../lib/usePageTitle'

// Swatch colours for the colour filter. Names match the `colour` values in the catalogue.
const SWATCH: Record<string, string> = {
  beige: '#e8dcc4', black: '#1c1917', blue: '#2563eb', brown: '#7c4a2d', green: '#15803d',
  grey: '#9ca3af', navy: '#1e293b', orange: '#ea580c', pink: '#f9a8d4', red: '#dc2626',
  white: '#ffffff', yellow: '#facc15',
}

const ORDER = ['top', 'bottom', 'dress']
const CATEGORY_LABEL: Record<string, string> = { '': 'All', top: 'Tops', bottom: 'Bottoms', dress: 'Dresses' }

export default function Lookbook() {
  // Filters live in the URL (?category=top&colour=red) so a filtered view can be bookmarked or shared.
  const [params, setParams] = useSearchParams()
  usePageTitle('Lookbook')
  const filters = {
    category: params.get('category') ?? '',
    colour: params.get('colour') ?? '',
    occasion: params.get('occasion') ?? '',
    max_price: params.get('max_price') ?? '',
  }

  const [options, setOptions] = useState<FilterOptions | null>(null)
  const [garments, setGarments] = useState<Garment[] | null>(null)
  const [error, setError] = useState(false)

  useEffect(() => {
    getFilterOptions().then(setOptions).catch(() => setError(true))
  }, [])

  const query = params.toString()
  useEffect(() => {
    setGarments(null)
    getGarments(Object.fromEntries(new URLSearchParams(query)))
      .then(setGarments)
      .catch(() => setError(true))
  }, [query])

  function setFilter(key: string, value: string) {
    const next = new URLSearchParams(params)
    if (value === '' || next.get(key) === value) next.delete(key)
    else next.set(key, value)
    setParams(next, { replace: true })
  }

  const hasFilters = Object.values(filters).some(Boolean)

  return (
    <div>
      <header className="mb-8">
        <p className="text-xs uppercase tracking-[0.25em] text-accent">The collection</p>
        <h1 className="font-display text-5xl mt-2">Lookbook</h1>
      </header>

      {/* Filter bar */}
      <div className="border-y border-line py-4 mb-8 flex flex-col gap-4 lg:flex-row lg:items-center lg:justify-between">
        <div className="flex flex-wrap gap-1 lg:shrink-0">
          {['', ...ORDER.filter((c) => options?.categories.includes(c))].map((c) => (
            <button
              key={c || 'all'}
              onClick={() => setFilter('category', c)}
              className={`px-3 sm:px-4 py-2 text-xs sm:text-sm uppercase tracking-widest ${
                filters.category === c ? 'bg-ink text-paper' : 'hover:bg-line/60'
              }`}
            >
              {CATEGORY_LABEL[c] ?? c}
            </button>
          ))}
        </div>

        <div className="flex flex-wrap items-center gap-5 text-sm">
          <div className="flex flex-wrap items-center gap-1.5" role="group" aria-label="Colour">
            {options?.colours.map((c) => (
              <button
                key={c}
                title={c}
                aria-label={c}
                aria-pressed={filters.colour === c}
                onClick={() => setFilter('colour', c)}
                className={`size-6 rounded-full border border-line ring-offset-2 ring-offset-paper ${
                  filters.colour === c ? 'ring-2 ring-ink' : ''
                }`}
                style={{ backgroundColor: SWATCH[c] ?? c }}
              />
            ))}
          </div>

          <select
            value={filters.occasion}
            onChange={(e) => setFilter('occasion', e.target.value)}
            className="bg-transparent border border-line px-3 py-2 capitalize"
            aria-label="Occasion"
          >
            <option value="">Any occasion</option>
            {options?.occasions.map((o) => (
              <option key={o} value={o}>{o}</option>
            ))}
          </select>

          {options && (
            <label className="flex items-center gap-2">
              <span className="text-muted">Up to</span>
              <input
                type="range"
                min={options.min_price}
                max={options.max_price}
                step={100}
                value={filters.max_price || options.max_price}
                onChange={(e) =>
                  setFilter('max_price', Number(e.target.value) >= options.max_price ? '' : e.target.value)
                }
                className="accent-ink w-28"
              />
              <span className="w-16">{formatPrice(Number(filters.max_price) || options.max_price)}</span>
            </label>
          )}

          {hasFilters && (
            <button onClick={() => setParams({}, { replace: true })} className="underline text-muted hover:text-ink">
              Clear
            </button>
          )}
        </div>
      </div>

      {/* Results */}
      {error ? (
        <p className="text-muted">Couldn't load the lookbook. Is the backend running?</p>
      ) : garments === null ? (
        <div className="grid grid-cols-2 gap-6 md:grid-cols-3 lg:grid-cols-4">
          {Array.from({ length: 8 }).map((_, i) => (
            <div key={i} className="aspect-[3/4] bg-line/50 animate-pulse" />
          ))}
        </div>
      ) : garments.length === 0 ? (
        <p className="py-16 text-center text-muted">No pieces match these filters.</p>
      ) : (
        <>
          <p className="text-xs text-muted mb-4">{garments.length} pieces</p>
          <div className="grid grid-cols-2 gap-x-6 gap-y-10 md:grid-cols-3 lg:grid-cols-4">
            {garments.map((g) => (
              <GarmentCard key={g.id} garment={g} />
            ))}
          </div>
        </>
      )}
    </div>
  )
}
