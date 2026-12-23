import { useEffect, useMemo, useRef, useState } from 'react'
import { useSearchParams } from 'react-router-dom'
import GarmentStrip from '../components/GarmentStrip'
import SaveLookButton from '../components/SaveLookButton'
import {
  engineName, formatPrice, getGarment, getJob, getModels, isRealAI, waitHint, startMix,
  type Garment, type MixStep, type ModelPhoto,
} from '../lib/api'
import { usePageTitle } from '../lib/usePageTitle'

const POLL_MS = 1200
const STEP_LABEL: Record<string, string> = { top: 'the top', bottom: 'the bottom', dress: 'the dress' }

export default function MixMatch() {
  // The outfit lives in the URL (?model=3&top=5&bottom=24) so a look can be bookmarked or shared.
  const [params, setParams] = useSearchParams()
  usePageTitle('Mix & Match')
  const modelId = Number(params.get('model')) || null
  const topId = Number(params.get('top')) || null
  const bottomId = Number(params.get('bottom')) || null
  const dressId = Number(params.get('dress')) || null
  const mode: 'separates' | 'dress' = dressId || params.get('mode') === 'dress' ? 'dress' : 'separates'

  const [models, setModels] = useState<ModelPhoto[]>([])
  const [gender, setGender] = useState<'women' | 'men'>('women')
  const [picked, setPicked] = useState<Record<number, Garment>>({}) // garment details by id, for names/prices
  const [steps, setSteps] = useState<MixStep[] | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [busy, setBusy] = useState(false)

  useEffect(() => {
    getModels().then((ms) => {
      setModels(ms)
      const current = ms.find((m) => m.id === modelId)
      if (current) setGender(current.gender)
      else if (ms[0]) update({ model: String(ms[0].id) })
    })
  }, [])

  // Fetch names/prices for garments that came from the URL.
  useEffect(() => {
    for (const id of [topId, bottomId, dressId]) {
      if (id && !picked[id]) getGarment(id).then((g) => setPicked((p) => ({ ...p, [g.id]: g }))).catch(() => {})
    }
  }, [topId, bottomId, dressId, picked])

  function update(changes: Record<string, string | null>) {
    const next = new URLSearchParams(params)
    next.delete('show')
    for (const [k, v] of Object.entries(changes)) {
      if (v === null) next.delete(k)
      else next.set(k, v)
    }
    setParams(next, { replace: true })
    setSteps(null) // outfit changed: the old result no longer matches
    setError(null)
  }

  function choose(key: 'top' | 'bottom' | 'dress', g: Garment | null) {
    if (g) setPicked((p) => ({ ...p, [g.id]: g }))
    update({ [key]: g ? String(g.id) : null })
  }

  async function createLook() {
    if (!modelId) return
    setBusy(true)
    setError(null)
    try {
      const res = await startMix(
        mode === 'dress'
          ? { model_id: modelId, dress_id: dressId ?? undefined }
          : { model_id: modelId, top_id: topId ?? undefined, bottom_id: bottomId ?? undefined },
      )
      setSteps(res.steps)
    } catch (e) {
      setError((e as Error).message)
    } finally {
      setBusy(false)
    }
  }

  // Poll every step until the last one is done or any step failed.
  const stepIds = steps?.map((s) => s.id).join(',')
  const finished = steps && (steps.some((s) => s.status === 'failed') || steps[steps.length - 1].status === 'done')
  useEffect(() => {
    if (!steps || finished) return
    const t = window.setTimeout(async () => {
      try {
        const fresh = await Promise.all(steps.map((s) => getJob(s.id)))
        setSteps(steps.map((s, i) => ({ ...s, ...fresh[i] })))
      } catch {
        setError('Lost track of this look. Please create it again.')
        setSteps(null)
      }
    }, POLL_MS)
    return () => window.clearTimeout(t)
  }, [stepIds, steps, finished])

  const model = models.find((m) => m.id === modelId)
  const finalStep = steps?.[steps.length - 1]
  const failed = steps?.find((s) => s.status === 'failed')
  const currentIndex = steps ? steps.findIndex((s) => s.status !== 'done') : -1

  const chosen = useMemo(
    () => (mode === 'dress' ? [dressId] : [topId, bottomId]).filter(Boolean).map((id) => picked[id!]).filter(Boolean),
    [mode, topId, bottomId, dressId, picked],
  )
  const total = chosen.reduce((sum, g) => sum + g.price, 0)
  const canCreate = !!modelId && (mode === 'dress' ? !!dressId : !!(topId || bottomId))

  // Opening a shared link that already names a full outfit shows the look straight away
  // (it was generated before, so the cache answers instantly).
  const autoStarted = useRef(false)
  useEffect(() => {
    if (autoStarted.current || !canCreate) return
    autoStarted.current = true
    if (params.get('show') === '1') createLook()
  })

  return (
    <div>
      <header className="mb-8">
        <p className="text-xs uppercase tracking-[0.25em] text-accent">Style it</p>
        <h1 className="font-display text-5xl mt-2">Mix &amp; Match</h1>
      </header>

      <div className="grid gap-8 lg:grid-cols-[7rem_minmax(0,1fr)_minmax(0,1.1fr)]">
        {/* Models */}
        <section aria-label="Choose a model" className="order-2 lg:order-1">
          <div className="flex lg:flex-col gap-1 mb-3 text-xs uppercase tracking-widest">
            {(['women', 'men'] as const).map((g) => (
              <button key={g} onClick={() => setGender(g)} className={`px-2 py-1 text-left uppercase ${gender === g ? 'bg-ink text-paper' : 'hover:bg-line/60'}`}>
                {g}
              </button>
            ))}
          </div>
          <div className="flex lg:flex-col gap-2 overflow-x-auto">
            {models.filter((m) => m.gender === gender).map((m) => (
              <button
                key={m.id}
                onClick={() => update({ model: String(m.id) })}
                aria-pressed={m.id === modelId}
                className={`shrink-0 text-left outline-offset-2 ${m.id === modelId ? 'outline-2 outline-ink' : 'opacity-70 hover:opacity-100'}`}
              >
                <img src={m.image_url} alt={m.name} className="w-20 lg:w-full aspect-[3/4] object-cover" />
                <span className="block text-xs mt-1">{m.name}</span>
              </button>
            ))}
          </div>
        </section>

        {/* Stage */}
        <section aria-label="Your look" className="order-1 lg:order-2">
          <div className="relative aspect-[3/4] bg-line/40 overflow-hidden">
            {finalStep?.status === 'done' && finalStep.result_url ? (
              <img src={finalStep.result_url} alt="The finished look" className="h-full w-full object-cover" />
            ) : (
              model && <img src={model.image_url} alt={model.name} className={`h-full w-full object-cover ${steps && !failed ? 'opacity-60' : ''}`} />
            )}

            {steps && !finished && (
              <div className="absolute inset-x-0 bottom-0 bg-paper/90 p-4" role="status" aria-live="polite">
                <p className="font-display text-xl">
                  Step {currentIndex + 1} of {steps.length} · adding {STEP_LABEL[steps[currentIndex]?.category]}
                </p>
                {isRealAI(steps[0]?.provider) && (
                  <p className="text-xs text-muted mt-0.5">Each step takes {waitHint(steps[0]?.provider)}.</p>
                )}
                <div className="mt-2 flex gap-1">
                  {steps.map((s, i) => (
                    <div key={s.id} className={`h-1 flex-1 ${s.status === 'done' ? 'bg-ink' : i === currentIndex ? 'bg-ink/40 animate-pulse' : 'bg-line'}`} />
                  ))}
                </div>
              </div>
            )}
            {failed && (
              <div className="absolute inset-x-0 bottom-0 bg-paper/95 p-4" role="alert">
                <p className="font-display text-xl">That didn't work</p>
                <p className="text-sm text-muted mt-1">{failed.error}</p>
              </div>
            )}
          </div>
          <p className="mt-2 text-xs uppercase tracking-widest text-muted flex justify-between">
            <span>{model?.name ?? ''}</span>
            {finalStep?.status === 'done' && <span>engine: {engineName(finalStep.provider)}</span>}
          </p>
          {finalStep?.status === 'done' && (
            <div className="mt-4">
              <SaveLookButton jobId={finalStep.id} />
            </div>
          )}
        </section>

        {/* Outfit builder */}
        <section aria-label="Build the outfit" className="order-3 min-w-0">
          <div className="flex gap-1 mb-6 text-xs uppercase tracking-widest">
            <button
              onClick={() => update({ mode: null, dress: null })}
              className={`px-3 py-1.5 ${mode === 'separates' ? 'bg-ink text-paper' : 'hover:bg-line/60'}`}
            >
              Top + bottom
            </button>
            <button
              onClick={() => update({ mode: 'dress', top: null, bottom: null })}
              className={`px-3 py-1.5 ${mode === 'dress' ? 'bg-ink text-paper' : 'hover:bg-line/60'}`}
            >
              Dress
            </button>
          </div>

          {mode === 'separates' ? (
            <>
              <Row title="Top" picked={topId ? picked[topId] : undefined}>
                <GarmentStrip category="top" selectedId={topId} onSelect={(g) => choose('top', g)} allowNone />
              </Row>
              <Row title="Bottom" picked={bottomId ? picked[bottomId] : undefined}>
                <GarmentStrip category="bottom" selectedId={bottomId} onSelect={(g) => choose('bottom', g)} allowNone />
              </Row>
            </>
          ) : (
            <Row title="Dress" picked={dressId ? picked[dressId] : undefined}>
              <GarmentStrip category="dress" selectedId={dressId} onSelect={(g) => choose('dress', g)} />
            </Row>
          )}

          <div className="border-t border-line pt-5 mt-2 flex items-center justify-between gap-4">
            <div>
              <p className="text-xs uppercase tracking-widest text-muted">Total</p>
              <p className="font-display text-3xl">{formatPrice(total)}</p>
            </div>
            <button
              onClick={createLook}
              disabled={!canCreate || busy || (!!steps && !finished)}
              className="bg-ink text-paper px-8 py-3 text-sm uppercase tracking-widest disabled:opacity-40"
            >
              {busy ? 'Starting…' : finalStep?.status === 'done' ? 'Created ✓' : 'Create look'}
            </button>
          </div>
          {error && <p role="alert" className="mt-3 text-sm text-red-700">{error}</p>}
        </section>
      </div>
    </div>
  )
}

function Row({ title, picked, children }: { title: string; picked?: Garment; children: React.ReactNode }) {
  return (
    <div className="mb-6">
      <div className="flex items-baseline justify-between mb-2">
        <h2 className="text-xs uppercase tracking-[0.2em]">{title}</h2>
        <span className="text-sm text-muted truncate ml-3">{picked ? `${picked.name} · ${formatPrice(picked.price)}` : 'None'}</span>
      </div>
      {children}
    </div>
  )
}
