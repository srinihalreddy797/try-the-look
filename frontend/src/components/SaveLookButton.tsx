import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { deleteLook, listLooks, saveLook } from '../lib/api'

/** Heart button that saves / unsaves a finished try-on result. */
export default function SaveLookButton({ jobId }: { jobId: string }) {
  const [lookId, setLookId] = useState<string | null | undefined>(undefined) // undefined = still checking
  const [busy, setBusy] = useState(false)

  useEffect(() => {
    listLooks()
      .then((looks) => setLookId(looks.find((l) => l.job.id === jobId)?.id ?? null))
      .catch(() => setLookId(null))
  }, [jobId])

  async function toggle() {
    setBusy(true)
    try {
      if (lookId) {
        await deleteLook(lookId)
        setLookId(null)
      } else {
        setLookId((await saveLook(jobId)).id)
      }
    } finally {
      setBusy(false)
    }
  }

  const saved = !!lookId
  return (
    <span className="inline-flex items-center gap-3">
      <button
        onClick={toggle}
        disabled={busy || lookId === undefined}
        aria-pressed={saved}
        className={`inline-flex items-center gap-2 px-5 py-3 text-sm uppercase tracking-widest border border-ink disabled:opacity-50 ${
          saved ? 'bg-ink text-paper' : 'hover:bg-line/60'
        }`}
      >
        <span aria-hidden className="text-base leading-none">{saved ? '♥' : '♡'}</span>
        {saved ? 'Saved' : 'Save look'}
      </button>
      {saved && <Link to="/saved" className="text-sm underline text-muted hover:text-ink">View saved</Link>}
    </span>
  )
}
