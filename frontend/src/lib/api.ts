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
