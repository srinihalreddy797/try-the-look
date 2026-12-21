import { Link } from 'react-router-dom'
import { formatPrice, type Garment } from '../lib/api'

export default function GarmentCard({ garment }: { garment: Garment }) {
  return (
    <article className="group min-w-0">
      <div className="relative aspect-[3/4] overflow-hidden bg-white">
        <img
          src={garment.image_url}
          alt={garment.name}
          loading="lazy"
          className="h-full w-full object-cover transition-transform duration-500 group-hover:scale-105"
        />
        <Link
          to={`/try-on?garment=${garment.id}`}
          className="absolute inset-x-3 bottom-3 bg-ink/90 text-paper text-center text-xs uppercase tracking-widest py-2.5
                     opacity-100 md:opacity-0 md:translate-y-2 md:group-hover:opacity-100 md:group-hover:translate-y-0
                     focus:opacity-100 focus:translate-y-0 transition"
        >
          Try it on
        </Link>
      </div>
      <div className="mt-3 flex items-baseline justify-between gap-2">
        <h3 className="font-display text-xl leading-tight">{garment.name}</h3>
        <span className="text-sm whitespace-nowrap">{formatPrice(garment.price)}</span>
      </div>
      <p className="text-xs uppercase tracking-widest text-muted mt-1">
        {garment.colour} · {garment.occasion}
      </p>
    </article>
  )
}
