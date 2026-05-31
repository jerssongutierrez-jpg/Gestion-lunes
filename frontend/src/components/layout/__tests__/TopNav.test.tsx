/**
 * Tests del componente TopNav.
 * Verifica: logo, 8 NavLinks, botón hamburger y callback onMenuClick.
 */
import { render, screen, fireEvent } from '@testing-library/react'
import { describe, it, expect, vi } from 'vitest'
import { MemoryRouter } from 'react-router-dom'
import TopNav from '../TopNav'

function renderTopNav(props: { onMenuClick?: () => void } = {}) {
  return render(
    <MemoryRouter>
      <TopNav {...props} />
    </MemoryRouter>
  )
}

// ── Logo ──────────────────────────────────────────────────────────────────────

describe('TopNav — logo', () => {
  it('muestra el título "ICFES Saber 11"', () => {
    renderTopNav()
    expect(screen.getByText('ICFES Saber 11')).toBeInTheDocument()
  })
})

// ── NavLinks ──────────────────────────────────────────────────────────────────

describe('TopNav — navegación', () => {
  const labels = ['Dashboard', 'Tendencias', 'Geografía', 'Instituciones',
                  'Áreas', 'Equidad', 'Modelo', 'Exportar']

  it('renderiza exactamente 8 NavLinks', () => {
    renderTopNav()
    const links = screen.getAllByRole('link')
    expect(links).toHaveLength(8)
  })

  labels.forEach((label) => {
    it(`renderiza el link "${label}"`, () => {
      renderTopNav()
      expect(screen.getByText(label)).toBeInTheDocument()
    })
  })

  it('el link "Dashboard" apunta a "/"', () => {
    renderTopNav()
    const link = screen.getByText('Dashboard').closest('a')
    expect(link).toHaveAttribute('href', '/')
  })

  it('el link "Tendencias" apunta a "/tendencias"', () => {
    renderTopNav()
    const link = screen.getByText('Tendencias').closest('a')
    expect(link).toHaveAttribute('href', '/tendencias')
  })

  it('el link "Exportar" apunta a "/exportar"', () => {
    renderTopNav()
    const link = screen.getByText('Exportar').closest('a')
    expect(link).toHaveAttribute('href', '/exportar')
  })
})

// ── Botón hamburger ───────────────────────────────────────────────────────────

describe('TopNav — botón hamburger', () => {
  it('renderiza un botón con aria-label "Abrir filtros"', () => {
    renderTopNav()
    expect(screen.getByRole('button', { name: /abrir filtros/i })).toBeInTheDocument()
  })

  it('llama a onMenuClick cuando se hace click en el botón hamburger', () => {
    const onMenuClick = vi.fn()
    renderTopNav({ onMenuClick })
    fireEvent.click(screen.getByRole('button', { name: /abrir filtros/i }))
    expect(onMenuClick).toHaveBeenCalledTimes(1)
  })

  it('no lanza error si onMenuClick no está definido', () => {
    renderTopNav()
    expect(() => {
      fireEvent.click(screen.getByRole('button', { name: /abrir filtros/i }))
    }).not.toThrow()
  })
})

// ── Accesibilidad básica ──────────────────────────────────────────────────────

describe('TopNav — accesibilidad', () => {
  it('el header tiene role implícito "banner"', () => {
    renderTopNav()
    expect(screen.getByRole('banner')).toBeInTheDocument()
  })

  it('la navegación tiene role "navigation"', () => {
    renderTopNav()
    expect(screen.getByRole('navigation')).toBeInTheDocument()
  })
})
