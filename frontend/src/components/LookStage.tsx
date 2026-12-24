import { useCallback, useEffect, useRef, useState, type PointerEvent } from 'react'
import { Link } from 'react-router-dom'
import { formatPrice, mixLink, type FeaturedLook } from '../lib/api'
import SaveLookButton from './SaveLookButton'

const two = (n: number) => String(n).padStart(2, '0')
const mod = (n: number, m: number) => ((n % m) + m) % m

/** Where each kind of piece sits on a standing person, as a share of their height. */
const PIN_TOP = { top: '27%', dress: '36%', bottom: '58%' }

/**
 * The home page stage: cut-out models standing in a row. Drag, use the ruler, the arrows or the
 * keyboard to move along the row; click the front model to look closer.
 *
 * `position` is a decimal number (1.5 = halfway between look 2 and 3). Every frame it glides
 * towards `target`, and each model's place, size and blur follow from its distance to `position`.
 * This is written straight to the elements, because re-rendering React 60 times a second is slow.
 */
export default function LookStage({ looks }: { looks: FeaturedLook[] }) {
  const n = looks.length
  const [active, setActive] = useState(0)
  const [zoomed, setZoomed] = useState(false)
  const [pinned, setPinned] = useState<number | null>(null) // garment id picked with a hotspot

  const stage = useRef<HTMLDivElement>(null)
  const figures = useRef<(HTMLDivElement | null)[]>([])
  const closeButton = useRef<HTMLButtonElement>(null)
  const motion = useRef({ position: -1.4, target: 0, zoom: 0, zoomTarget: 0, frame: 0 })
  const drag = useRef({ startX: 0, startTarget: 0, down: false, moved: false })

  const draw = useCallback(() => {
    const el = stage.current
    if (!el) return
    const { position, zoom } = motion.current
    const gap = Math.max(Math.min(el.clientWidth * 0.19, el.clientHeight * 0.31), 96)
    figures.current.forEach((figure, i) => {
      if (!figure) return
      // Distance from the front, going the short way round so the row never ends.
      const d = mod(i - position + n / 2, n) - n / 2
      const far = Math.abs(d)
      const front = Math.max(0, 1 - far)
      const x = Math.sign(d) * (Math.min(far, 1) * 1.2 + Math.max(far - 1, 0) * 0.86) * gap * (1 + zoom * 0.5)
      const scale = Math.max(1 - far * 0.13, 0.6) * (1 + front * zoom * 0.15)
      const visible = Math.max(0, Math.min(1, (Math.min(n / 2, 3) - far) * 2)) * (1 - (1 - front) * zoom)
      figure.style.transform = `translateX(calc(-50% + ${x.toFixed(1)}px)) translateY(${(-far * 1.6).toFixed(2)}%) scale(${scale.toFixed(4)})`
      figure.style.opacity = visible.toFixed(3)
      figure.style.filter = far > 0.05 ? `blur(${Math.min(far * 0.9, 2.5).toFixed(2)}px)` : 'none'
      figure.style.zIndex = String(100 - Math.round(far * 10))
      figure.style.visibility = visible < 0.02 ? 'hidden' : 'visible'
    })
  }, [n])

  const animate = useCallback(() => {
    const m = motion.current
    if (m.frame) return
    const instant = matchMedia('(prefers-reduced-motion: reduce)').matches
    let last = performance.now()
    const step = (now: number) => {
      const ease = instant ? 1 : 1 - Math.exp(-(now - last) / 130)
      last = now
      m.position += (m.target - m.position) * ease
      m.zoom += (m.zoomTarget - m.zoom) * ease
      const settled = Math.abs(m.target - m.position) < 0.002 && Math.abs(m.zoomTarget - m.zoom) < 0.002
      if (settled) {
        m.position = m.target
        m.zoom = m.zoomTarget
      }
      draw()
      m.frame = settled ? 0 : requestAnimationFrame(step)
    }
    m.frame = requestAnimationFrame(step)
  }, [draw])

  useEffect(() => {
    const m = motion.current
    draw()
    animate()
    const resize = new ResizeObserver(draw)
    if (stage.current) resize.observe(stage.current)
    return () => {
      resize.disconnect()
      cancelAnimationFrame(m.frame)
      m.frame = 0
    }
  }, [draw, animate])

  function glideTo(target: number) {
    motion.current.target = target
    setActive(mod(Math.round(target), n))
    setPinned(null)
    animate()
  }

  /** Go to look number i by the shortest way round. */
  function goTo(i: number) {
    const from = Math.round(motion.current.target)
    glideTo(from + mod(i - from + Math.floor(n / 2), n) - Math.floor(n / 2))
  }
  const move = (by: number) => glideTo(Math.round(motion.current.target) + by)

  function zoom(on: boolean) {
    motion.current.zoomTarget = on ? 1 : 0
    setZoomed(on)
    setPinned(null)
    animate()
    if (on) requestAnimationFrame(() => closeButton.current?.focus({ preventScroll: true }))
    else figures.current[active]?.querySelector('button')?.focus({ preventScroll: true })
  }

  function onPointerDown(e: PointerEvent) {
    if (e.button !== 0) return
    drag.current = { startX: e.clientX, startTarget: motion.current.target, down: true, moved: false }
  }
  function onPointerMove(e: PointerEvent) {
    const d = drag.current
    if (!d.down || zoomed) return
    const dx = e.clientX - d.startX
    if (!d.moved && Math.abs(dx) < 6) return // a tiny wobble is still a click
    if (!d.moved) stage.current?.setPointerCapture(e.pointerId)
    d.moved = true
    glideTo(d.startTarget - dx / Math.max(stage.current!.clientWidth * 0.2, 110))
  }
  function onPointerUp() {
    if (drag.current.down && drag.current.moved) glideTo(Math.round(motion.current.target))
    drag.current.down = false
  }

  const look = looks[active]
  return (
    <section
      aria-label="Try the Look"
      className="grid lg:grid-cols-[minmax(0,1fr)_21rem] lg:h-[calc(100dvh-4.75rem)] lg:min-h-[38rem] lg:max-h-[60rem]"
      onKeyDown={(e) => {
        if (e.key === 'Escape' && zoomed) zoom(false)
        if ((e.target as HTMLElement).tagName === 'INPUT') return // the ruler handles its own arrow keys
        if (e.key === 'ArrowRight') move(1)
        if (e.key === 'ArrowLeft') move(-1)
      }}
    >
      <div className="relative flex min-w-0 flex-col">
        <header className="pointer-events-none relative z-20 px-5 pt-3 sm:px-8 lg:absolute lg:max-w-72">
          <h1 className="font-display text-3xl md:text-4xl">Try the Look.</h1>
          {zoomed ? (
            <p key={active} className="swap-in mt-2 text-sm">
              <span className="text-muted tabular-nums">Look {two(active + 1)}</span>
              <span className="block text-lg font-medium">{look.title}</span>
            </p>
          ) : (
            <p className="mt-2 text-sm text-muted">{n} looks styled by our AI. Tap a look to see it up close.</p>
          )}
        </header>

        <div
          ref={stage}
          onPointerDown={onPointerDown}
          onPointerMove={onPointerMove}
          onPointerUp={onPointerUp}
          onPointerCancel={onPointerUp}
          onClickCapture={(e) => {
            if (drag.current.moved) e.stopPropagation()
            drag.current.moved = false
          }}
          className={`relative h-[56svh] min-h-80 select-none overflow-hidden touch-pan-y lg:h-auto lg:flex-1 ${zoomed ? '' : 'cursor-grab active:cursor-grabbing'}`}
        >
          {looks.map((l, i) => {
            const front = i === active
            return (
              <div
                key={l.job_id}
                ref={(el) => { figures.current[i] = el }}
                className="absolute bottom-[5%] left-1/2 h-[80%] w-max origin-bottom will-change-transform"
              >
                <span aria-hidden className="absolute -bottom-[2.5%] left-1/2 h-[5%] w-[115%] -translate-x-1/2 rounded-[50%] bg-[radial-gradient(closest-side,rgb(0_0_0/0.28),transparent)]" />
                <button
                  type="button"
                  tabIndex={front ? 0 : -1}
                  aria-label={front ? (zoomed ? `Close ${l.title}` : `Look closer at ${l.title}`) : `Go to ${l.title}`}
                  onClick={() => (front ? zoom(!zoomed) : goTo(i))}
                  className={`relative block h-full ${front && !zoomed ? 'cursor-zoom-in' : 'cursor-pointer'}`}
                >
                  <img src={l.cutout_url!} alt="" draggable={false} className="h-full w-auto max-w-none" />
                </button>
                {front && zoomed && l.garments.map((g) => (
                  <button
                    key={g.id}
                    type="button"
                    aria-label={`Show ${g.name} in the list`}
                    aria-pressed={pinned === g.id}
                    onClick={() => setPinned(pinned === g.id ? null : g.id)}
                    style={{ top: PIN_TOP[g.category] }}
                    className="swap-in group absolute left-1/2 grid size-11 -translate-x-1/2 place-items-center"
                  >
                    <span className={`grid size-7 place-items-center rounded-full bg-white/75 shadow-md transition-transform group-hover:scale-110 ${pinned === g.id ? 'scale-110 ring-2 ring-ink' : ''}`}>
                      <span className="size-2 rounded-full bg-ink" />
                    </span>
                  </button>
                ))}
              </div>
            )
          })}
        </div>

        {zoomed && (
          <button
            ref={closeButton}
            type="button"
            aria-label="Back to all looks"
            onClick={() => zoom(false)}
            className="absolute right-5 top-3 z-30 grid size-11 place-items-center rounded-full border border-line bg-white hover:border-ink"
          >
            <Icon d="M6 6l12 12M18 6L6 18" />
          </button>
        )}

        {/* Ruler */}
        <div className="flex items-end gap-3 px-5 pb-6 pt-2 sm:px-8">
          <ArrowButton label="Previous look" d="M19 12H5m6-6-6 6 6 6" onClick={() => move(-1)} />
          <div className="relative min-w-0 flex-1">
            <p className="mb-2 truncate text-center text-sm" aria-live="polite">
              <span className="mr-2 text-muted tabular-nums">{two(active + 1)}</span>
              <span className="font-medium">{look.title}</span>
            </p>
            <div className="relative h-11">
              <div aria-hidden className="absolute inset-x-0 top-0 flex justify-between">
                {Array.from({ length: (n - 1) * 5 + 1 }).map((_, t) => {
                  const major = t % 5 === 0
                  const current = t === active * 5
                  return (
                    <span key={t} className="relative flex w-px justify-center">
                      <span className={`w-px origin-top transition-transform duration-300 ${current ? 'h-5 scale-x-[2] bg-ink' : major ? 'h-4 bg-ink/50' : 'h-2 bg-ink/25'}`} />
                      {major && (
                        <span className={`absolute top-6 text-xs tabular-nums ${current ? 'font-medium text-ink' : 'text-muted'}`}>{two(t / 5 + 1)}</span>
                      )}
                    </span>
                  )
                })}
              </div>
              <input
                type="range"
                min={0}
                max={n - 1}
                step={1}
                value={active}
                aria-label="Choose a look"
                aria-valuetext={`Look ${active + 1}: ${look.title}`}
                onChange={(e) => goTo(Number(e.target.value))}
                className="ruler absolute inset-0 h-full w-full cursor-ew-resize"
              />
            </div>
          </div>
          <ArrowButton label="Next look" d="M5 12h14m-6-6 6 6-6 6" onClick={() => move(1)} />
        </div>
      </div>

      {/* In this look */}
      <aside className="flex flex-col border-line bg-white/70 px-5 py-6 lg:overflow-y-auto lg:rounded-tl-2xl lg:border-l lg:border-t" aria-label="In this look">
        <div className="flex items-baseline justify-between">
          <h2 className="font-medium">In this look</h2>
          <p className="text-sm text-muted">{look.garments.length} {look.garments.length === 1 ? 'piece' : 'pieces'}</p>
        </div>
        <ul key={look.job_id} className="mt-4 space-y-3">
          {look.garments.map((g, i) => (
            <li
              key={g.id}
              style={{ animationDelay: `${i * 70}ms` }}
              className={`swap-in flex items-center gap-3 rounded-xl border bg-white p-2.5 transition-colors ${pinned === g.id ? 'border-ink' : 'border-line'}`}
            >
              <img src={g.image_url} alt="" width={64} height={80} className="h-20 w-16 shrink-0 object-contain" />
              <div className="min-w-0 flex-1">
                <p className="text-sm font-medium leading-snug">{g.name}</p>
                <p className="text-xs capitalize text-muted">{g.category}</p>
                <p className="mt-1 text-sm tabular-nums">{formatPrice(g.price)}</p>
              </div>
              <Link
                to={`/try-on?garment=${g.id}`}
                aria-label={`Try ${g.name} on your photo`}
                title="Try on your photo"
                className="grid size-11 shrink-0 place-items-center rounded-full border border-line hover:border-ink"
              >
                <Icon d="M12 5v14M5 12h14" />
              </Link>
            </li>
          ))}
        </ul>

        <div className="mt-6 lg:mt-auto lg:pt-6">
          <p className="text-sm text-muted">Worn by {look.model.name}. Picture made by AI.</p>
          <div className="mt-3 flex items-baseline justify-between border-t border-line pt-3">
            <span className="text-sm">Full look</span>
            <span className="text-lg font-medium tabular-nums">{formatPrice(look.total_price)}</span>
          </div>
          <Link
            to={mixLink(look.model.id, look.garments)}
            className="mt-4 flex items-center justify-center gap-2 rounded-lg bg-ink px-5 py-3.5 text-sm font-medium text-white hover:bg-black"
          >
            Restyle this look <Icon d="M5 12h14m-6-6 6 6-6 6" />
          </Link>
          <div className="mt-3"><SaveLookButton key={look.job_id} jobId={look.job_id} /></div>
        </div>
      </aside>
    </section>
  )
}

function Icon({ d }: { d: string }) {
  return (
    <svg aria-hidden viewBox="0 0 24 24" className="size-4" fill="none" stroke="currentColor" strokeWidth="1.75" strokeLinecap="round" strokeLinejoin="round">
      <path d={d} />
    </svg>
  )
}

function ArrowButton({ label, d, onClick }: { label: string; d: string; onClick: () => void }) {
  return (
    <button type="button" aria-label={label} onClick={onClick} className="grid size-11 shrink-0 place-items-center rounded-full border border-line hover:border-ink active:bg-line">
      <Icon d={d} />
    </button>
  )
}
