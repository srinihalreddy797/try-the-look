import { useEffect, useState } from 'react'
import { useNavigate, useSearchParams } from 'react-router-dom'
import GarmentPicker from '../components/GarmentPicker'
import PhotoUpload from '../components/PhotoUpload'
import {
  deleteUpload, formatPrice, getGarment, getHealth, getModels, isOnlineAI, savedPhoto, startTryOn,
  type Garment, type ModelPhoto, type UploadedPhoto,
} from '../lib/api'
import { usePageTitle } from '../lib/usePageTitle'

// The person can be the user's own photo or one of our models (handy for demos).
type Person = { kind: 'upload'; photo: UploadedPhoto } | { kind: 'model'; model: ModelPhoto }

export default function TryOn() {
  const navigate = useNavigate()
  usePageTitle('Try on yourself')
  const [params] = useSearchParams()
  const [person, setPerson] = useState<Person | null>(() => {
    const p = savedPhoto.get()
    return p ? { kind: 'upload', photo: p } : null
  })
  const [models, setModels] = useState<ModelPhoto[]>([])
  const [garment, setGarment] = useState<Garment | null>(null)
  const [starting, setStarting] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [engine, setEngine] = useState<string>()

  useEffect(() => {
    getModels().then(setModels).catch(() => {})
    getHealth().then((h) => setEngine(h.tryon_provider)).catch(() => {})
    const id = Number(params.get('garment'))
    if (id) getGarment(id).then(setGarment).catch(() => {})
  }, [params])

  // If the saved photo was deleted on the server (or the DB was reset), forget it.
  useEffect(() => {
    if (person?.kind !== 'upload') return
    fetch(person.photo.image_url, { method: 'HEAD' }).then((r) => {
      if (r.status === 404) { savedPhoto.clear(); setPerson(null) }
    })
  }, [person])

  function handleUploaded(photo: UploadedPhoto) {
    savedPhoto.set(photo)
    setPerson({ kind: 'upload', photo })
  }

  async function removePhoto() {
    if (person?.kind !== 'upload') return
    if (!confirm('Delete your photo and all try-on results made from it?')) return
    await deleteUpload(person.photo.id).catch(() => {})
    savedPhoto.clear()
    setPerson(null)
  }

  async function tryItOn() {
    if (!person || !garment) return
    setStarting(true)
    setError(null)
    try {
      const job = await startTryOn({
        garment_id: garment.id,
        ...(person.kind === 'upload' ? { upload_id: person.photo.id } : { model_id: person.model.id }),
      })
      navigate(`/try-on/${job.id}`)
    } catch (e) {
      setError((e as Error).message)
      setStarting(false)
    }
  }

  const personImage = person?.kind === 'upload' ? person.photo.image_url : person?.model.image_url

  return (
    <div>
      <header className="mb-8">
        <p className="text-xs uppercase tracking-[0.25em] text-accent">Virtual fitting room</p>
        <h1 className="font-display text-5xl mt-2">Try on yourself</h1>
      </header>

      <div className="grid gap-10 lg:grid-cols-[1fr_1.4fr]">
        {/* Step 1: who */}
        <section>
          <h2 className="text-xs uppercase tracking-[0.2em] mb-4">1 · Your photo</h2>
          {person ? (
            <div>
              <img src={personImage} alt="Person to dress" className="w-full aspect-[3/4] max-h-[28rem] object-contain bg-line/40" />
              <div className="mt-3 flex gap-4 text-sm">
                <button onClick={() => setPerson(null)} className="underline text-muted hover:text-ink">Change</button>
                {person.kind === 'upload' && (
                  <button onClick={removePhoto} className="underline text-red-700">Delete my photo</button>
                )}
              </div>
            </div>
          ) : (
            <>
              <PhotoUpload onUploaded={handleUploaded} onlineAI={isOnlineAI(engine)} />
              {models.length > 0 && (
                <div className="mt-6">
                  <p className="text-xs text-muted mb-2">Or try it on one of our models:</p>
                  <div className="flex gap-2 overflow-x-auto pb-1">
                    {models.map((m) => (
                      <button key={m.id} onClick={() => setPerson({ kind: 'model', model: m })} title={m.name} className="shrink-0 hover:opacity-80">
                        <img src={m.image_url} alt={m.name} className="h-24 w-[4.5rem] object-cover" />
                      </button>
                    ))}
                  </div>
                </div>
              )}
            </>
          )}
        </section>

        {/* Step 2: what */}
        <section>
          <h2 className="text-xs uppercase tracking-[0.2em] mb-4">2 · Choose a piece</h2>
          <GarmentPicker selected={garment} onSelect={setGarment} />
        </section>
      </div>

      {/* Step 3: go */}
      <div className="mt-10 border-t border-line pt-6 flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <p className="text-sm text-muted">
          {garment ? <>Selected: <span className="text-ink">{garment.name}</span> · {formatPrice(garment.price)}</> : 'Pick a photo and a piece to continue.'}
        </p>
        <div className="flex flex-col items-end gap-2">
          <button
            onClick={tryItOn}
            disabled={!person || !garment || starting}
            className="bg-ink text-paper px-8 py-3 text-sm uppercase tracking-widest disabled:opacity-40"
          >
            {starting ? 'Starting…' : 'Try it on'}
          </button>
          {error && <p role="alert" className="text-sm text-red-700">{error}</p>}
        </div>
      </div>
    </div>
  )
}
