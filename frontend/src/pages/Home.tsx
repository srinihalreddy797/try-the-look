import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { engineName, formatPrice, getFeatured, getHealth, mixLink, type FeaturedLook, type Health } from '../lib/api'
import { usePageTitle } from '../lib/usePageTitle'

export default function Home() {
  usePageTitle()
  const [health, setHealth] = useState<Health | null>(null)
  const [error, setError] = useState(false)
  const [featured, setFeatured] = useState<FeaturedLook[] | null>(null)

  useEffect(() => {
    getHealth().then(setHealth).catch(() => setError(true))
    getFeatured().then(setFeatured).catch(() => setFeatured([]))
  }, [])

  // Hero pictures: two featured AI looks if we have them, otherwise two plain model photos.
  const hero = featured && featured.length >= 2
    ? [featured[0], featured[2] ?? featured[1]].map((f) => ({ src: f.result_url, alt: `${f.title}: AI look on ${f.model.name}` }))
    : [{ src: '/media/models/hana.jpg', alt: 'Model in a white dress' }, { src: '/media/models/theo.jpg', alt: 'Model in a white tank and shorts' }]

  return (
    <div>
      <section className="grid gap-10 md:grid-cols-2 md:items-center">
        <div>
          <p className="text-xs uppercase tracking-[0.25em] text-accent">The digital fitting room</p>
          <h1 className="font-display text-5xl md:text-6xl leading-[1.05] mt-3">See the outfit before you wear it.</h1>
          <p className="mt-5 text-muted max-w-md">
            Browse the lookbook, mix tops and bottoms on real models, and try garments on a photo of yourself with AI.
          </p>
          <div className="mt-8 flex flex-wrap gap-3">
            <Link to="/lookbook" className="bg-ink text-paper px-6 py-3 text-sm uppercase tracking-widest">Browse lookbook</Link>
            <Link to="/try-on" className="border border-ink px-6 py-3 text-sm uppercase tracking-widest">Try it on</Link>
          </div>

          <p className="mt-10 text-xs text-muted flex items-center gap-2">
            <span className={`inline-block size-2 rounded-full ${health ? 'bg-green-600' : error ? 'bg-red-600' : 'bg-stone-400'}`} />
            {health
              ? `Backend connected · try-on engine: ${engineName(health.tryon_provider)}`
              : error
                ? 'Backend not reachable. Is uvicorn running on port 8000?'
                : 'Checking backend…'}
          </p>
        </div>

        <div className="grid grid-cols-2 gap-3">
          <img src={hero[0].src} alt={hero[0].alt} className="aspect-[3/4] w-full object-cover bg-line/40" />
          <img src={hero[1].src} alt={hero[1].alt} className="aspect-[3/4] w-full object-cover bg-line/40 mt-12" />
        </div>
      </section>

      {/* How it works */}
      <section className="mt-24 grid gap-8 border-y border-line py-10 sm:grid-cols-3">
        {[
          ['01', 'Browse', 'Filter tops, bottoms and dresses by colour, occasion and price.', '/lookbook'],
          ['02', 'Mix & match', 'Put any top and bottom together on a realistic model.', '/mix'],
          ['03', 'Try it on', 'Upload a full-body photo and see a piece on yourself.', '/try-on'],
        ].map(([n, title, text, to]) => (
          <Link key={n} to={to} className="group block">
            <p className="font-display text-4xl text-accent">{n}</p>
            <h2 className="mt-2 text-sm uppercase tracking-[0.2em] group-hover:underline">{title}</h2>
            <p className="mt-2 text-sm text-muted">{text}</p>
          </Link>
        ))}
      </section>

      {/* Featured looks, generated in advance with the real AI */}
      {featured && featured.length > 0 && (
        <section className="mt-20">
          <div className="flex items-end justify-between gap-4 mb-8">
            <div>
              <p className="text-xs uppercase tracking-[0.25em] text-accent">Styled by AI</p>
              <h2 className="font-display text-4xl mt-2">Featured looks</h2>
            </div>
            <Link to="/mix" className="text-sm underline text-muted hover:text-ink whitespace-nowrap">Create your own</Link>
          </div>
          <div className="grid grid-cols-2 gap-x-6 gap-y-10 md:grid-cols-4">
            {featured.map((f) => (
              <Link key={f.job_id} to={mixLink(f.model.id, f.garments)} className="group block min-w-0">
                <div className="aspect-[3/4] overflow-hidden bg-line/40">
                  <img src={f.result_url} alt={`${f.title} on ${f.model.name}`} loading="lazy"
                       className="h-full w-full object-cover transition-transform duration-500 group-hover:scale-105" />
                </div>
                <h3 className="font-display text-xl mt-3">{f.title}</h3>
                <p className="text-xs text-muted mt-1 truncate">{f.garments.map((g) => g.name).join(' + ')}</p>
                <p className="text-sm mt-1">{formatPrice(f.total_price)}</p>
              </Link>
            ))}
          </div>
        </section>
      )}
    </div>
  )
}
