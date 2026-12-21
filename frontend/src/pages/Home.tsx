import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { engineName, getHealth, type Health } from '../lib/api'

export default function Home() {
  const [health, setHealth] = useState<Health | null>(null)
  const [error, setError] = useState(false)

  useEffect(() => {
    getHealth().then(setHealth).catch(() => setError(true))
  }, [])

  return (
    <section className="grid gap-10 md:grid-cols-2 md:items-center">
      <div>
        <p className="text-xs uppercase tracking-[0.25em] text-accent">The digital fitting room</p>
        <h1 className="font-display text-5xl md:text-6xl leading-[1.05] mt-3">
          See the outfit before you wear it.
        </h1>
        <p className="mt-5 text-muted max-w-md">
          Browse the lookbook, mix tops and bottoms on real models, and try garments on a photo of
          yourself with AI.
        </p>
        <div className="mt-8 flex flex-wrap gap-3">
          <Link to="/lookbook" className="bg-ink text-paper px-6 py-3 text-sm uppercase tracking-widest">
            Browse lookbook
          </Link>
          <Link to="/try-on" className="border border-ink px-6 py-3 text-sm uppercase tracking-widest">
            Try it on
          </Link>
        </div>

        <p className="mt-10 text-xs text-muted flex items-center gap-2">
          <span
            className={`inline-block size-2 rounded-full ${
              health ? 'bg-green-600' : error ? 'bg-red-600' : 'bg-stone-400'
            }`}
          />
          {health
            ? `Backend connected · try-on engine: ${engineName(health.tryon_provider)}`
            : error
              ? 'Backend not reachable. Is uvicorn running on port 8000?'
              : 'Checking backend…'}
        </p>
      </div>

      {/* Two model photos from the catalogue, magazine-cover style */}
      <div className="grid grid-cols-2 gap-3">
        <img src="/media/models/hana.jpg" alt="Model in a white dress" className="aspect-[3/4] w-full object-cover" />
        <img src="/media/models/theo.jpg" alt="Model in a white tank and shorts" className="aspect-[3/4] w-full object-cover mt-12" />
      </div>
    </section>
  )
}
