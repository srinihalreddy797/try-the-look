import { useEffect, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import SaveLookButton from '../components/SaveLookButton'
import { engineName, getGarment, getJob, getModels, formatPrice, isRealAI, waitHint, type Garment, type TryOnJob } from '../lib/api'
import { usePageTitle } from '../lib/usePageTitle'

const POLL_MS = 1200

export default function TryOnResult() {
  const { jobId } = useParams()
  const [job, setJob] = useState<TryOnJob | null>(null)
  const [garment, setGarment] = useState<Garment | null>(null)
  const [personUrl, setPersonUrl] = useState<string | null>(null)
  const [notFound, setNotFound] = useState(false)
  usePageTitle(garment ? `${garment.name} try-on` : 'Try-on')
  const [seconds, setSeconds] = useState(0)

  // Poll the job until it is done or failed. The backend does the slow work in the background.
  useEffect(() => {
    if (!jobId) return
    let stopped = false
    let timer: number

    async function poll() {
      try {
        const j = await getJob(jobId!)
        if (stopped) return
        setJob(j)
        if (j.status === 'queued' || j.status === 'running') timer = window.setTimeout(poll, POLL_MS)
      } catch {
        if (!stopped) setNotFound(true)
      }
    }
    poll()
    return () => { stopped = true; window.clearTimeout(timer) }
  }, [jobId])

  // Elapsed-time counter while waiting, so the user knows it hasn't frozen.
  const waiting = !job || job.status === 'queued' || job.status === 'running'
  useEffect(() => {
    if (!waiting) return
    const t = window.setInterval(() => setSeconds((s) => s + 1), 1000)
    return () => window.clearInterval(t)
  }, [waiting])

  // Load the "before" pictures once we know what the job is about.
  useEffect(() => {
    if (!job) return
    if (!garment) getGarment(job.garment_id).then(setGarment).catch(() => {})
    if (!personUrl) {
      if (job.upload_id) setPersonUrl(`/api/uploads/${job.upload_id}/image`)
      else getModels().then((ms) => setPersonUrl(ms.find((m) => m.id === job.model_id)?.image_url ?? null))
    }
  }, [job, garment, personUrl])

  if (notFound) {
    return (
      <div className="py-20 text-center">
        <h1 className="font-display text-4xl">Result not found</h1>
        <p className="mt-3 text-muted">It may have been deleted along with the photo.</p>
        <Link to="/try-on" className="inline-block mt-6 underline">Start a new try-on</Link>
      </div>
    )
  }

  return (
    <div>
      <header className="mb-8 flex flex-wrap items-end justify-between gap-4">
        <div>
          <p className="text-xs uppercase tracking-[0.25em] text-accent">Your look</p>
          <h1 className="font-display text-5xl mt-2">{garment?.name ?? 'Try-on'}</h1>
          {garment && <p className="text-muted mt-1">{formatPrice(garment.price)}</p>}
        </div>
        <div className="flex flex-wrap items-center gap-3">
          {job?.status === 'done' && <SaveLookButton jobId={job.id} />}
          <Link to="/try-on" className="border border-ink px-6 py-3 text-sm uppercase tracking-widest">Try another piece</Link>
        </div>
      </header>

      <div className="grid gap-6 md:grid-cols-[1fr_1fr_1.4fr] items-start">
        <Figure label="Before" src={personUrl} />
        <Figure label="The piece" src={garment?.image_url ?? null} white />

        <figure>
          <div className="aspect-[3/4] bg-line/40 flex items-center justify-center overflow-hidden">
            {job?.status === 'done' && job.result_url ? (
              <img src={job.result_url} alt="Try-on result" className="h-full w-full object-contain" />
            ) : job?.status === 'failed' ? (
              <div className="p-8 text-center">
                <p className="font-display text-2xl">That didn't work</p>
                <p className="mt-2 text-sm text-muted">{job.error}</p>
                <Link to="/try-on" className="inline-block mt-4 underline text-sm">Try again</Link>
              </div>
            ) : (
              <div className="text-center" role="status" aria-live="polite">
                <div className="mx-auto size-10 rounded-full border-2 border-line border-t-ink animate-spin" />
                <p className="mt-4 font-display text-2xl">Dressing you up…</p>
                <p className="mt-1 text-xs text-muted">{job?.status === 'running' ? 'Generating' : 'In the queue'} · {seconds}s</p>
                {isRealAI(job?.provider) && <p className="mt-3 text-xs text-muted max-w-56 mx-auto">AI try-on usually takes {waitHint(job?.provider)}.</p>}
              </div>
            )}
          </div>
          <figcaption className="mt-2 text-xs uppercase tracking-widest text-muted flex justify-between">
            <span>After</span>
            {job?.status === 'done' && <span>{job.cached ? 'from cache · ' : ''}engine: {engineName(job.provider)}</span>}
          </figcaption>
        </figure>
      </div>
    </div>
  )
}

function Figure({ label, src, white }: { label: string; src: string | null; white?: boolean }) {
  return (
    <figure>
      <div className={`aspect-[3/4] overflow-hidden ${white ? 'bg-white' : 'bg-line/40'}`}>
        {src && <img src={src} alt={label} className="h-full w-full object-contain" />}
      </div>
      <figcaption className="mt-2 text-xs uppercase tracking-widest text-muted">{label}</figcaption>
    </figure>
  )
}
