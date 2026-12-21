import { Link } from 'react-router-dom'
import { usePageTitle } from '../lib/usePageTitle'

export default function NotFound() {
  usePageTitle('Page not found')
  return (
    <div className="py-24 text-center">
      <p className="text-xs uppercase tracking-[0.25em] text-accent">404</p>
      <h1 className="font-display text-5xl mt-3">This page isn't in the collection</h1>
      <p className="mt-4 text-muted">The link may be old or mistyped.</p>
      <Link to="/" className="inline-block mt-8 bg-ink text-paper px-6 py-3 text-sm uppercase tracking-widest">Back to home</Link>
    </div>
  )
}
