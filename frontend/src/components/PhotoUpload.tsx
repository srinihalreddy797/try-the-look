import { useRef, useState, type DragEvent } from 'react'
import { MAX_UPLOAD_MB, uploadPhoto, type UploadedPhoto } from '../lib/api'

type Props = { onUploaded: (photo: UploadedPhoto) => void; onlineAI?: boolean }

export default function PhotoUpload({ onUploaded, onlineAI }: Props) {
  const input = useRef<HTMLInputElement>(null)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [dragging, setDragging] = useState(false)

  async function handle(file: File | undefined) {
    if (!file) return
    setError(null)
    setBusy(true)
    try {
      onUploaded(await uploadPhoto(file))
    } catch (e) {
      setError((e as Error).message)
    } finally {
      setBusy(false)
      if (input.current) input.current.value = ''
    }
  }

  function onDrop(e: DragEvent) {
    e.preventDefault()
    setDragging(false)
    handle(e.dataTransfer.files[0])
  }

  return (
    <div>
      <button
        type="button"
        onClick={() => input.current?.click()}
        onDragOver={(e) => { e.preventDefault(); setDragging(true) }}
        onDragLeave={() => setDragging(false)}
        onDrop={onDrop}
        disabled={busy}
        className={`w-full aspect-[4/3] sm:aspect-[3/4] max-h-[28rem] border border-dashed flex flex-col items-center justify-center gap-3 px-6 text-center transition-colors ${
          dragging ? 'border-ink bg-line/60' : 'border-muted/50 hover:border-ink hover:bg-line/30'
        }`}
      >
        <span className="font-display text-2xl">{busy ? 'Uploading…' : 'Upload your photo'}</span>
        <span className="text-sm text-muted">Drag it here or click to choose. JPG, PNG or WebP, up to {MAX_UPLOAD_MB} MB.</span>
      </button>
      <input ref={input} type="file" accept="image/jpeg,image/png,image/webp" hidden onChange={(e) => handle(e.target.files?.[0])} />
      {error && <p role="alert" className="mt-3 text-sm text-red-700">{error}</p>}

      <ul className="mt-4 text-xs text-muted space-y-1">
        <li>· Full body, standing, facing the camera</li>
        <li>· Plain background and good light work best</li>
        <li>· Your photo stays private and you can delete it any time</li>
        {onlineAI && <li>· To create the result, your photo is sent to an AI service on Hugging Face</li>}
      </ul>
    </div>
  )
}
