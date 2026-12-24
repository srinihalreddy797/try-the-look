// Small helpers for calling the FastAPI backend.
// In development, Vite forwards /api/* and /media/* to http://localhost:8000 (see vite.config.ts).

export type Health = { status: string; tryon_provider: string }

export type Garment = {
  id: number
  slug: string
  name: string
  category: 'top' | 'bottom' | 'dress'
  colour: string
  occasion: string
  price: number
  image_url: string
}

export type ModelPhoto = {
  id: number
  slug: string
  name: string
  gender: 'women' | 'men'
  image_url: string
}

export type FilterOptions = {
  categories: string[]
  colours: string[]
  occasions: string[]
  min_price: number
  max_price: number
}

async function get<T>(path: string): Promise<T> {
  const res = await fetch(path)
  if (!res.ok) throw new Error(`${path} failed: ${res.status}`)
  return res.json()
}

export const getHealth = () => get<Health>('/api/health')
export const getFilterOptions = () => get<FilterOptions>('/api/garments/filters')
export const getModels = () => get<ModelPhoto[]>('/api/models')

export function getGarments(filters: Record<string, string>) {
  const params = new URLSearchParams(Object.entries(filters).filter(([, v]) => v !== ''))
  return get<Garment[]>(`/api/garments?${params}`)
}

export const formatPrice = (rupees: number) => `₹${rupees.toLocaleString('en-IN')}`

// ---------- Phase 3: uploads and try-on jobs ----------

export type UploadedPhoto = { id: string; image_url: string; width: number; height: number }

export type TryOnJob = {
  id: string
  status: 'queued' | 'running' | 'done' | 'failed'
  garment_id: number
  upload_id: string | null
  model_id: number | null
  provider: string
  result_url: string | null
  error: string | null
  cached?: boolean
}

export const MAX_UPLOAD_MB = 10
const ALLOWED_TYPES = ['image/jpeg', 'image/png', 'image/webp']

async function send<T>(path: string, init: RequestInit): Promise<T> {
  const res = await fetch(path, init)
  if (!res.ok) {
    // FastAPI puts the reason in `detail`; show it to the user when it's a plain sentence.
    const body = await res.json().catch(() => null)
    throw new Error(typeof body?.detail === 'string' ? body.detail : `Request failed (${res.status})`)
  }
  return res.status === 204 ? (undefined as T) : res.json()
}

export async function uploadPhoto(file: File): Promise<UploadedPhoto> {
  // Quick checks in the browser for instant feedback. The server checks again; never trust only the browser.
  if (!ALLOWED_TYPES.includes(file.type)) throw new Error('Please choose a JPG, PNG or WebP image.')
  if (file.size > MAX_UPLOAD_MB * 1024 * 1024) throw new Error(`Image is too large. The limit is ${MAX_UPLOAD_MB} MB.`)
  const form = new FormData()
  form.append('file', file)
  return send('/api/uploads', { method: 'POST', body: form })
}

export const deleteUpload = (id: string) => send<void>(`/api/uploads/${id}`, { method: 'DELETE' })

export const getGarment = (id: number) => get<Garment>(`/api/garments/${id}`)

export function startTryOn(body: { garment_id: number; upload_id?: string; model_id?: number }) {
  return send<TryOnJob>('/api/tryon', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
  })
}

export const getJob = (id: string) => send<TryOnJob>(`/api/tryon/${id}`, {})

// Remember the user's uploaded photo in this browser only, so a page refresh doesn't lose it.
const PHOTO_KEY = 'trythelook.photo'
export const savedPhoto = {
  get: (): UploadedPhoto | null => JSON.parse(localStorage.getItem(PHOTO_KEY) ?? 'null'),
  set: (p: UploadedPhoto) => localStorage.setItem(PHOTO_KEY, JSON.stringify(p)),
  clear: () => localStorage.removeItem(PHOTO_KEY),
}

// ---------- Phase 4: Mix & Match ----------

export type MixStep = TryOnJob & { category: Garment['category'] }
export type MixResponse = { final_job_id: string; cached: boolean; steps: MixStep[] }

export function startMix(body: {
  model_id?: number
  upload_id?: string
  top_id?: number
  bottom_id?: number
  dress_id?: number
}) {
  return send<MixResponse>('/api/mix', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
  })
}

// ---------- Phase 5: real AI engine ----------

/** "hf_space:fashn-ai/fashn-vton-1.5" → "fashn-vton-1.5"; "mock" stays "mock". */
export const engineName = (provider: string) => provider.split('/').pop()!.replace(/^(hf_space|local):/, '')

export const isRealAI = (provider: string | undefined) => !!provider && provider !== 'mock'

/** True when photos are sent over the internet to Hugging Face (not the mock or this computer's GPU). */
export const isOnlineAI = (provider: string | undefined) => !!provider?.startsWith('hf_space')

/** How long one try-on takes, for the waiting screens. */
export const waitHint = (provider: string | undefined) =>
  isOnlineAI(provider) ? '30–60 seconds on the free online GPU' : "about 2 minutes on this computer's graphics card"

// ---------- Phase 6: saved looks ----------

export type LookPiece = Pick<Garment, 'id' | 'name' | 'category' | 'colour' | 'occasion' | 'price' | 'image_url'>
export type Look = {
  id: string
  name: string
  created_at: string
  job: TryOnJob
  person: { kind: 'model' | 'upload'; id: number | string; name: string; image_url: string }
  garments: LookPiece[]
  total_price: number
}

/** A random id for this browser, created on first use. It's how the server knows which saved looks are ours. */
function ownerId(): string {
  const KEY = 'trythelook.owner'
  let id = localStorage.getItem(KEY)
  if (!id) {
    id = crypto.randomUUID()
    localStorage.setItem(KEY, id)
  }
  return id
}

const ownerHeaders = () => ({ 'X-Owner-Id': ownerId(), 'Content-Type': 'application/json' })

export const listLooks = () => send<Look[]>('/api/looks', { headers: ownerHeaders() })
export const saveLook = (jobId: string) =>
  send<Look>('/api/looks', { method: 'POST', headers: ownerHeaders(), body: JSON.stringify({ job_id: jobId }) })
export const deleteLook = (id: string) => send<void>(`/api/looks/${id}`, { method: 'DELETE', headers: ownerHeaders() })

/** Where to reopen a look: Mix & Match for our models, the result page for the user's own photo. */
export function lookLink(look: Look): string {
  if (look.person.kind === 'upload') return `/try-on/${look.job.id}`
  return mixLink(Number(look.person.id), look.garments)
}

// ---------- Phase 7: featured looks ----------

export type FeaturedLook = {
  title: string
  job_id: string
  result_url: string
  /** Transparent cut-out of the person, for the home stage. Null if it hasn't been made. */
  cutout_url: string | null
  model: { id: number; name: string }
  garments: { id: number; name: string; category: Garment['category']; price: number; image_url: string }[]
  total_price: number
}

export const getFeatured = () => get<FeaturedLook[]>('/api/featured')

/** Link that opens Mix & Match with this outfit and shows it straight away (it's cached). */
export function mixLink(modelId: number | null, garments: { id: number; category: string }[], show = true) {
  const p = new URLSearchParams()
  if (modelId) p.set('model', String(modelId))
  for (const g of garments) p.set(g.category, String(g.id))
  if (garments.some((g) => g.category === 'dress')) p.set('mode', 'dress')
  if (show) p.set('show', '1')
  return `/mix?${p}`
}
