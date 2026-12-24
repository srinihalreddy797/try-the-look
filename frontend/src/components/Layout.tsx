import { NavLink, Outlet, useLocation } from 'react-router-dom'

const links = [
  { to: '/lookbook', label: 'Lookbook' },
  { to: '/mix', label: 'Mix & Match' },
  { to: '/try-on', label: 'Try On' },
  { to: '/saved', label: 'Saved' },
]

export default function Layout() {
  const home = useLocation().pathname === '/' // the home stage uses the full window width
  return (
    <div className="min-h-screen flex flex-col">
      <a href="#main" className="sr-only focus:not-sr-only focus:absolute focus:m-2 focus:bg-ink focus:text-paper focus:px-4 focus:py-2">
        Skip to content
      </a>
      <header>
        <div className="px-5 sm:px-8 py-4 flex flex-wrap items-center justify-between gap-3">
          <NavLink to="/" className="font-display text-xl">
            TryTheLook
          </NavLink>
          <nav className="flex gap-5 sm:gap-7 text-sm">
            {links.map((l) => (
              <NavLink
                key={l.to}
                to={l.to}
                className={({ isActive }) =>
                  `py-2 border-b ${isActive ? 'border-ink' : 'border-transparent text-muted hover:text-ink'}`
                }
              >
                {l.label}
              </NavLink>
            ))}
          </nav>
        </div>
      </header>

      <main id="main" className={home ? 'flex-1' : 'flex-1 mx-auto w-full max-w-6xl px-5 py-10'}>
        <Outlet />
      </main>

      <footer className="border-t border-line text-xs text-muted">
        <div className="mx-auto max-w-6xl px-5 py-4">
          TryTheLook · GRIET AI&amp;ML mini project · Sample images: open try-on research demos, for academic use
        </div>
      </footer>
    </div>
  )
}
