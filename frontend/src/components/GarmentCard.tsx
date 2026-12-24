import { Link } from 'react-router-dom'
import { formatPrice, mixLink, type Garment } from '../lib/api'

export default function GarmentCard({ garment }: { garment: Garment }) {
  return (
    <article className="group min-w-0">
      <div className="relative rounded-lg aspect-[3/4] overflow-hidden bg-white">
        <img
          src={garment.image_url}
          alt={garment.name}
          loading="lazy"
          className="h-full w-full object-cover transition-transform duration-500 group-hover:scale-105"
        />
        {/* Actions: always visible on phones, appear on hover (or keyboard focus) on bigger screens */}
        <div
          className="absolute inset-x-3 bottom-3 grid grid-cols-2 gap-1.5 transition
                     md:opacity-0 md:translate-y-2 md:group-hover:opacity-100 md:group-hover:translate-y-0
                     md:group-focus-within:opacity-100 md:group-focus-within:translate-y-0"
        >
          <Link
            to={`/try-on?garment=${garment.id}`}
            className="bg-ink/90 text-paper text-center text-[0.65rem] sm:text-xs uppercase tracking-[0.08em] py-2.5"
          >
            Try on
          </Link>
          <Link
            to={mixLink(null, [garment], false)}
            className="bg-paper/95 text-ink border border-ink/25 text-center text-[0.65rem] sm:text-xs uppercase tracking-[0.08em] py-2.5"
          >
            Style it
          </Link>
        </div>
      </div>
      <div className="mt-3 flex items-baseline justify-between gap-2">
        <h3 className="font-display text-xl leading-tight">{garment.name}</h3>
        <span className="text-sm whitespace-nowrap">{formatPrice(garment.price)}</span>
      </div>
      <p className="text-xs uppercase tracking-[0.08em] text-muted mt-1">
        {garment.colour} · {garment.occasion}
      </p>
    </article>
  )
}
