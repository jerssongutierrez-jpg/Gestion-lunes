import { NavLink } from 'react-router-dom'

const NAV_ITEMS = [
  { to: '/',              label: 'Dashboard' },
  { to: '/tendencias',    label: 'Tendencias' },
  { to: '/geografia',     label: 'Geografía' },
  { to: '/instituciones', label: 'Instituciones' },
  { to: '/areas',         label: 'Áreas' },
  { to: '/equidad',       label: 'Equidad' },
  { to: '/modelo',        label: 'Modelo' },
  { to: '/exportar',      label: 'Exportar' },
]

export default function TopNav({ onMenuClick }: { onMenuClick?: () => void }) {
  return (
    <header className="fixed top-0 left-0 w-full z-50 h-16 flex items-center px-4 gap-4 md:gap-8 bg-[#0e1515] border-b border-[#3c494a]">
      {/* Hamburger — solo visible en móvil */}
      <button
        className="md:hidden p-1 text-[#bac9c9] hover:text-[#55eff4] transition-colors"
        onClick={onMenuClick}
        aria-label="Abrir filtros"
      >
        <span className="material-symbols-outlined" style={{ fontSize: '22px' }}>menu</span>
      </button>
      <span className="text-headline-lg font-sans font-bold text-[#55eff4] tracking-[-0.02em] whitespace-nowrap">
        ICFES Saber 11
      </span>
      <nav className="hidden md:flex items-end h-full gap-0">
        {NAV_ITEMS.map(({ to, label }) => (
          <NavLink
            key={to}
            to={to}
            end={to === '/'}
            className={({ isActive }) =>
              `px-4 pb-4 pt-5 text-label-caps font-sans uppercase tracking-[0.05em] transition-colors duration-150 border-b-2 ${
                isActive
                  ? 'text-[#55eff4] border-[#55eff4]'
                  : 'text-[#bac9c9] border-transparent hover:text-[#55eff4]'
              }`
            }
          >
            {label}
          </NavLink>
        ))}
      </nav>
    </header>
  )
}
