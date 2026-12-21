import { formatPrice, type Garment } from '../lib/api'

export default function GarmentCard({ garment }: { garment: Garment }) {
  return (
    <article className="group min-w-0">
      <div className="aspect-[3/4] overflow-hidden bg-white">
        <img
          src={garment.image_url}
          alt={garment.name}
          loading="lazy"
          className="h-full w-full object-cover transition-transform duration-500 group-hover:scale-105"
        />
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
