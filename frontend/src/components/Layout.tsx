import { NavLink, Outlet } from 'react-router-dom'

const links = [
  { to: '/lookbook', label: 'Lookbook' },
  { to: '/mix', label: 'Mix & Match' },
  { to: '/try-on', label: 'Try On' },
  { to: '/saved', label: 'Saved' },
]

export default function Layout() {
  return (
    <div className="min-h-screen flex flex-col">
      <header className="border-b border-line">
        <div className="mx-auto max-w-6xl px-5 py-4 flex flex-wrap items-center justify-between gap-3">
          <NavLink to="/" className="font-display text-3xl tracking-tight">
            TryTheLook
          </NavLink>
          <nav className="flex gap-4 sm:gap-5 text-xs sm:text-sm uppercase tracking-[0.12em] sm:tracking-[0.15em]">
            {links.map((l) => (
              <NavLink
                key={l.to}
                to={l.to}
                className={({ isActive }) =>
                  `py-1 border-b ${isActive ? 'border-ink' : 'border-transparent text-muted hover:text-ink'}`
                }
              >
                {l.label}
              </NavLink>
            ))}
          </nav>
        </div>
      </header>

      <main className="flex-1 mx-auto w-full max-w-6xl px-5 py-10">
        <Outlet />
      </main>

      <footer className="border-t border-line text-xs text-muted">
        <div className="mx-auto max-w-6xl px-5 py-4">
          TryTheLook · GRIET AI&amp;ML mini project
        </div>
      </footer>
    </div>
  )
}
