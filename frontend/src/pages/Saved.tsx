import { useEffect, useState } from 'react'
import { Link, useSearchParams } from 'react-router-dom'
import { deleteLook, formatPrice, listLooks, lookLink, type Look } from '../lib/api'
import { usePageTitle } from '../lib/usePageTitle'

const MAX_COMPARE = 3

export default function Saved() {
  const [looks, setLooks] = useState<Look[] | null>(null)
  const [error, setError] = useState(false)
  // Ticked looks live in the URL (?compare=a,b) so the compare view survives a refresh.
  const [params, setParams] = useSearchParams()
  const compare = (params.get('compare') ?? '').split(',').filter(Boolean)
  const comparing = params.get('view') === 'compare'
  usePageTitle(comparing ? 'Compare looks' : 'Saved looks')

  useEffect(() => {
    listLooks().then(setLooks).catch(() => setError(true))
  }, [])

  function setCompare(ids: string[], view?: 'compare') {
    const next = new URLSearchParams()
    if (ids.length) next.set('compare', ids.join(','))
    if (view) next.set('view', view)
    setParams(next, { replace: !view })
  }

  function toggle(id: string) {
    if (compare.includes(id)) setCompare(compare.filter((x) => x !== id))
    else if (compare.length < MAX_COMPARE) setCompare([...compare, id])
  }

  async function remove(look: Look) {
    if (!confirm(`Remove "${look.name}" from saved looks?`)) return
    await deleteLook(look.id)
    setLooks((ls) => ls!.filter((l) => l.id !== look.id))
    setCompare(compare.filter((x) => x !== look.id))
  }

  if (error) return <p className="text-muted">Couldn't load your saved looks. Is the backend running?</p>

  const selected = (looks ?? []).filter((l) => compare.includes(l.id))
  if (comparing && looks) return <Compare looks={selected} onBack={() => setCompare(compare)} />

  return (
    <div>
      <header className="mb-8 flex flex-wrap items-end justify-between gap-4">
        <div>
          <p className="text-xs uppercase tracking-[0.25em] text-accent">Your wardrobe</p>
          <h1 className="font-display text-5xl mt-2">Saved looks</h1>
        </div>
        {looks && looks.length > 1 && (
          <div className="flex items-center gap-4">
            <span className="text-sm text-muted">
              {compare.length ? `${compare.length} selected` : `Tick up to ${MAX_COMPARE} looks to compare`}
            </span>
            <button
              onClick={() => setCompare(compare, 'compare')}
              disabled={compare.length < 2}
              className="bg-ink text-paper px-6 py-3 text-sm uppercase tracking-widest disabled:opacity-40"
            >
              Compare
            </button>
          </div>
        )}
      </header>

      {looks === null ? (
        <div className="grid grid-cols-2 gap-6 md:grid-cols-3 lg:grid-cols-4">
          {Array.from({ length: 4 }).map((_, i) => <div key={i} className="aspect-[3/4] bg-line/50 animate-pulse" />)}
        </div>
      ) : looks.length === 0 ? (
        <div className="py-20 text-center">
          <p className="font-display text-3xl">No saved looks yet</p>
          <p className="mt-2 text-muted">Create a look and tap ♡ Save look to keep it here.</p>
          <div className="mt-6 flex flex-wrap justify-center gap-3">
            <Link to="/mix" className="bg-ink text-paper px-6 py-3 text-sm uppercase tracking-widest">Mix &amp; Match</Link>
            <Link to="/try-on" className="border border-ink px-6 py-3 text-sm uppercase tracking-widest">Try on yourself</Link>
          </div>
        </div>
      ) : (
        <div className="grid grid-cols-2 gap-x-6 gap-y-10 md:grid-cols-3 lg:grid-cols-4">
          {looks.map((look) => {
            const ticked = compare.includes(look.id)
            const full = !ticked && compare.length >= MAX_COMPARE
            return (
              <article key={look.id} className="min-w-0">
                <div className={`relative aspect-[3/4] bg-line/40 overflow-hidden outline-offset-2 ${ticked ? 'outline-2 outline-ink' : ''}`}>
                  <Link to={lookLink(look)}>
                    <img src={look.job.result_url ?? ''} alt={look.name} className="h-full w-full object-cover" />
                  </Link>
                  <label
                    className={`absolute top-2 left-2 flex items-center gap-1.5 bg-paper/90 px-2 py-1 text-xs uppercase tracking-widest ${
                      full ? 'opacity-40' : 'cursor-pointer'
                    }`}
                  >
                    <input type="checkbox" checked={ticked} disabled={full} onChange={() => toggle(look.id)} className="accent-ink" />
                    Compare
                  </label>
                </div>
                <div className="mt-3 flex items-baseline justify-between gap-2">
                  <h2 className="font-display text-lg leading-tight line-clamp-2">{look.name}</h2>
                  <span className="text-sm whitespace-nowrap">{formatPrice(look.total_price)}</span>
                </div>
                <div className="mt-1 flex justify-between text-xs text-muted">
                  <span>{new Date(look.created_at).toLocaleDateString('en-IN', { day: 'numeric', month: 'short' })}</span>
                  <button onClick={() => remove(look)} className="underline hover:text-red-700">Remove</button>
                </div>
              </article>
            )
          })}
        </div>
      )}
    </div>
  )
}

function Compare({ looks, onBack }: { looks: Look[]; onBack: () => void }) {
  const cheapest = Math.min(...looks.map((l) => l.total_price))
  const cols = looks.length === 3 ? 'md:grid-cols-3' : 'md:grid-cols-2'

  return (
    <div>
      <header className="mb-8 flex flex-wrap items-end justify-between gap-4">
        <div>
          <p className="text-xs uppercase tracking-[0.25em] text-accent">Side by side</p>
          <h1 className="font-display text-5xl mt-2">Compare looks</h1>
        </div>
        <button onClick={onBack} className="border border-ink px-6 py-3 text-sm uppercase tracking-widest">← Back to saved</button>
      </header>

      {looks.length < 2 ? (
        <p className="text-muted">Pick at least two saved looks to compare.</p>
      ) : (
        <div className={`grid gap-8 ${cols}`}>
          {looks.map((look) => (
            <article key={look.id} className="min-w-0">
              <img src={look.job.result_url ?? ''} alt={look.name} className="w-full aspect-[3/4] object-cover bg-line/40" />
              <h2 className="font-display text-2xl mt-4 leading-tight">{look.name}</h2>

              <dl className="mt-4 border-t border-line text-sm">
                <Row label="Total">
                  <span className="font-display text-2xl">{formatPrice(look.total_price)}</span>
                  {look.total_price === cheapest && looks.length > 1 && (
                    <span className="ml-2 text-xs uppercase tracking-widest text-accent">Best price</span>
                  )}
                </Row>
                <Row label="Worn by">{look.person.name}</Row>
                <Row label="Occasion">
                  <span className="capitalize">{[...new Set(look.garments.map((g) => g.occasion))].join(', ')}</span>
                </Row>
              </dl>

              <ul className="mt-4 space-y-2">
                {look.garments.map((g) => (
                  <li key={g.id} className="flex items-center gap-3">
                    <img src={g.image_url} alt="" className="size-14 object-cover bg-white" />
                    <div className="min-w-0 flex-1">
                      <p className="truncate">{g.name}</p>
                      <p className="text-xs text-muted uppercase tracking-widest">{g.category} · {g.colour}</p>
                    </div>
                    <span className="text-sm">{formatPrice(g.price)}</span>
                  </li>
                ))}
              </ul>

              <Link to={lookLink(look)} className="inline-block mt-4 text-sm underline">Open this look</Link>
            </article>
          ))}
        </div>
      )}
    </div>
  )
}

function Row({ label, children }: { label: string; children: React.ReactNode }) {
  return (
    <div className="flex items-baseline justify-between py-2.5 border-b border-line">
      <dt className="text-xs uppercase tracking-widest text-muted">{label}</dt>
      <dd>{children}</dd>
    </div>
  )
}
