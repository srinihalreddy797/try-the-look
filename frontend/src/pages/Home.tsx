import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import LookStage from '../components/LookStage'
import { engineName, formatPrice, getFeatured, getHealth, mixLink, type FeaturedLook, type Health } from '../lib/api'
import { usePageTitle } from '../lib/usePageTitle'

const STEPS = [
  ['Browse', 'Filter tops, bottoms and dresses by colour, occasion and price.', '/lookbook'],
  ['Mix & match', 'Put any top and bottom together on a realistic model.', '/mix'],
  ['Try it on', 'Upload a full-body photo and see a piece on yourself.', '/try-on'],
]

export default function Home() {
  usePageTitle()
  const [health, setHealth] = useState<Health | null>(null)
  const [error, setError] = useState(false)
  const [featured, setFeatured] = useState<FeaturedLook[] | null>(null)

  useEffect(() => {
    getHealth().then(setHealth).catch(() => setError(true))
    getFeatured().then(setFeatured).catch(() => setFeatured([]))
  }, [])

  // The stage needs cut-out pictures and enough people to fill a row. Without them, show the simple intro.
  const cutouts = featured?.filter((f) => f.cutout_url) ?? []
  const onStage = cutouts.length >= 5 ? cutouts : []
  const others = featured?.filter((f) => !onStage.includes(f)) ?? []

  return (
    <div>
      {featured === null ? (
        <div className="h-[80svh] px-5 pt-3 sm:px-8" aria-busy="true">
          <h1 className="font-display text-3xl md:text-4xl">Try the Look.</h1>
          <p className="mt-2 text-sm text-muted">Getting the looks ready…</p>
        </div>
      ) : onStage.length > 0 ? (
        <LookStage looks={onStage} />
      ) : (
        <Intro />
      )}

      <div className="mx-auto max-w-6xl px-5 pb-16">
        <section className="mt-20 grid gap-8 sm:grid-cols-3">
          {STEPS.map(([title, text, to]) => (
            <Link key={to} to={to} className="group block border-t border-ink pt-4">
              <h2 className="font-display text-xl group-hover:underline underline-offset-4">{title}</h2>
              <p className="mt-2 text-sm text-muted">{text}</p>
            </Link>
          ))}
        </section>

        {others.length > 0 && (
          <section className="mt-20">
            <div className="mb-6 flex items-end justify-between gap-4">
              <h2 className="font-display text-3xl">{onStage.length ? 'More looks' : 'Featured looks'}</h2>
              <Link to="/mix" className="whitespace-nowrap text-sm underline text-muted hover:text-ink">Create your own</Link>
            </div>
            <div className="grid grid-cols-2 gap-x-6 gap-y-10 md:grid-cols-3">
              {others.map((f) => (
                <Link key={f.job_id} to={mixLink(f.model.id, f.garments)} className="group block min-w-0">
                  <div className="aspect-[3/4] overflow-hidden rounded-xl bg-line/40">
                    <img src={f.result_url} alt={`${f.title} on ${f.model.name}`} loading="lazy"
                         className="h-full w-full object-cover transition-transform duration-500 group-hover:scale-105" />
                  </div>
                  <h3 className="mt-3 font-medium">{f.title}</h3>
                  <p className="mt-1 truncate text-sm text-muted">{f.garments.map((g) => g.name).join(' + ')}</p>
                  <p className="mt-1 text-sm">{formatPrice(f.total_price)}</p>
                </Link>
              ))}
            </div>
          </section>
        )}

        <p className="mt-16 flex items-center gap-2 text-xs text-muted">
          <span className={`inline-block size-2 rounded-full ${health ? 'bg-green-600' : error ? 'bg-red-600' : 'bg-stone-400'}`} />
          {health
            ? `Backend connected · try-on engine: ${engineName(health.tryon_provider)}`
            : error
              ? 'Backend not reachable. Is uvicorn running on port 8000?'
              : 'Checking backend…'}
        </p>
      </div>
    </div>
  )
}

/** Shown when the cut-out looks haven't been generated on this computer. */
function Intro() {
  return (
    <section className="mx-auto grid max-w-6xl gap-10 px-5 pt-8 md:grid-cols-2 md:items-center">
      <div>
        <h1 className="font-display text-5xl md:text-6xl leading-[1.05]">Try the Look.</h1>
        <p className="mt-5 max-w-md text-muted">
          Browse the lookbook, mix tops and bottoms on real models, and try garments on a photo of yourself with AI.
        </p>
        <div className="mt-8 flex flex-wrap gap-3">
          <Link to="/lookbook" className="rounded-lg bg-ink px-6 py-3 text-sm font-medium text-paper">Browse lookbook</Link>
          <Link to="/try-on" className="rounded-lg border border-ink px-6 py-3 text-sm font-medium">Try it on</Link>
        </div>
      </div>
      <div className="grid grid-cols-2 gap-3">
        <img src="/media/models/hana.jpg" alt="Model in a white dress" className="aspect-[3/4] w-full rounded-xl object-cover" />
        <img src="/media/models/theo.jpg" alt="Model in a white tank and shorts" className="aspect-[3/4] w-full rounded-xl object-cover" />
      </div>
    </section>
  )
}
