import { Menu, X } from 'lucide-react'
import { useState } from 'react'
import { NavLink, Outlet, useLocation } from 'react-router'

import { ApiStatus } from '../components/ApiStatus'
import { NAV_ITEMS } from './navigation'

function Brand() {
  return (
    <div className="flex items-center gap-3">
      <img src="/favicon.svg" alt="" className="size-8" />
      <div className="leading-tight">
        <p className="font-semibold tracking-tight text-ink">STUDYLAB</p>
        <p className="font-mono text-xs text-muted">L1 · Maths-Info</p>
      </div>
    </div>
  )
}

function NavList({ onNavigate }: { onNavigate?: () => void }) {
  return (
    <ul className="space-y-1">
      {NAV_ITEMS.map(({ path, label, icon: Icon }) => (
        <li key={path}>
          <NavLink
            to={path}
            end={path === '/'}
            onClick={onNavigate}
            className={({ isActive }) =>
              [
                'group flex items-center gap-3 rounded-lg px-3 py-2.5 text-sm font-medium transition-colors',
                isActive
                  ? 'bg-accent/15 text-ink shadow-[inset_3px_0_0_var(--color-accent)]'
                  : 'text-muted hover:bg-raised hover:text-ink',
              ].join(' ')
            }
          >
            {({ isActive }) => (
              <>
                <Icon
                  className={`size-5 shrink-0 ${isActive ? 'text-accent' : 'text-muted group-hover:text-ink'}`}
                  aria-hidden="true"
                  strokeWidth={1.75}
                />
                {label}
              </>
            )}
          </NavLink>
        </li>
      ))}
    </ul>
  )
}

export function AppLayout() {
  const location = useLocation()
  // Le menu mobile n'est ouvert que sur la page où on l'a ouvert :
  // il se referme donc de lui-même à chaque changement de page (lien, retour arrière).
  const [menuOpenedOn, setMenuOpenedOn] = useState<string | null>(null)
  const menuOpen = menuOpenedOn === location.pathname
  const setMenuOpen = (open: boolean) => setMenuOpenedOn(open ? location.pathname : null)

  return (
    <div className="min-h-dvh lg:flex">
      <a
        href="#contenu"
        className="sr-only focus:not-sr-only focus:fixed focus:top-3 focus:left-3 focus:z-50 focus:rounded-lg focus:bg-accent-strong focus:px-4 focus:py-2 focus:text-white"
      >
        Aller au contenu
      </a>

      {/* Navigation latérale : fixe sur grand écran */}
      <aside className="hidden w-64 shrink-0 flex-col border-r border-line bg-surface lg:fixed lg:inset-y-0 lg:flex">
        <div className="px-5 pt-6 pb-8">
          <Brand />
        </div>
        <nav aria-label="Navigation principale" className="flex-1 overflow-y-auto px-3">
          <NavList />
        </nav>
        <div className="border-t border-line px-5 py-4">
          <ApiStatus />
        </div>
      </aside>

      {/* Barre supérieure et tiroir : téléphone et tablette */}
      <header className="sticky top-0 z-30 flex items-center justify-between border-b border-line bg-surface/95 px-4 py-3 backdrop-blur lg:hidden">
        <Brand />
        <button
          type="button"
          onClick={() => setMenuOpen(true)}
          className="rounded-lg p-2 text-muted hover:bg-raised hover:text-ink"
          aria-label="Ouvrir le menu"
          aria-expanded={menuOpen}
          aria-controls="menu-mobile"
        >
          <Menu className="size-6" aria-hidden="true" />
        </button>
      </header>

      {menuOpen && (
        <div className="fixed inset-0 z-40 lg:hidden" role="dialog" aria-modal="true" aria-label="Menu">
          <button
            type="button"
            className="absolute inset-0 bg-night/80"
            aria-label="Fermer le menu"
            onClick={() => setMenuOpen(false)}
          />
          <div
            id="menu-mobile"
            className="absolute inset-y-0 left-0 flex w-72 max-w-[85vw] flex-col border-r border-line bg-surface"
          >
            <div className="flex items-center justify-between px-5 pt-5 pb-6">
              <Brand />
              <button
                type="button"
                onClick={() => setMenuOpen(false)}
                className="rounded-lg p-2 text-muted hover:bg-raised hover:text-ink"
                aria-label="Fermer le menu"
              >
                <X className="size-5" aria-hidden="true" />
              </button>
            </div>
            <nav aria-label="Navigation principale" className="flex-1 overflow-y-auto px-3">
              <NavList onNavigate={() => setMenuOpen(false)} />
            </nav>
            <div className="border-t border-line px-5 py-4">
              <ApiStatus />
            </div>
          </div>
        </div>
      )}

      <main id="contenu" className="min-w-0 flex-1 lg:pl-64">
        <div className="mx-auto max-w-6xl px-4 py-8 sm:px-8 lg:py-10">
          <Outlet />
        </div>
      </main>
    </div>
  )
}
