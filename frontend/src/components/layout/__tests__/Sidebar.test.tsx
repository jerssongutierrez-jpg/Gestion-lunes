/**
 * Tests del componente Sidebar.
 * Verifica: renderizado de filtros, estado abierto/cerrado (HU-30),
 * tecla Escape, botón reset, y propagación de filtros al store.
 */
import { render, screen, fireEvent } from '@testing-library/react'
import { describe, it, expect, vi, beforeEach } from 'vitest'
import Sidebar from '../Sidebar'

// ── Mocks ────────────────────────────────────────────────────────────────────

const mockSetFilters = vi.fn()
const mockResetFilters = vi.fn()

const mockOpciones = {
  departments: ['Valle del Cauca', 'Antioquia', 'Cundinamarca'],
  municipalities: ['Cali', 'Medellín', 'Bogotá'],
  genders: ['M', 'F'],
  zones: ['URBANO', 'RURAL'],
  strata: ['Estrato 1', 'Estrato 2', 'Estrato 3'],
  school_types: ['Público', 'Privado'],
  years: [2010, 2011, 2012, 2022],
}

vi.mock('../../../hooks/useApi', () => ({
  useFiltrosOpciones: vi.fn(() => ({ data: mockOpciones })),
}))

vi.mock('../../../hooks/useFilters', () => ({
  useFilters: vi.fn((selector: (s: unknown) => unknown) => {
    const state = {
      yearStart: 2010,
      yearEnd: 2022,
      departments: [] as string[],
      municipalities: [] as string[],
      genders: [] as string[],
      zones: [] as string[],
      strata: [] as string[],
      schoolTypes: [] as string[],
      setFilters: mockSetFilters,
      resetFilters: mockResetFilters,
    }
    return selector ? selector(state) : state
  }),
}))

beforeEach(() => {
  vi.clearAllMocks()
})

// ── Renderizado básico ────────────────────────────────────────────────────────

describe('Sidebar — renderizado', () => {
  it('muestra el encabezado "Filtros"', () => {
    render(<Sidebar open={true} />)
    expect(screen.getByText('Filtros')).toBeInTheDocument()
  })

  it('muestra el label de rango de año', () => {
    render(<Sidebar open={true} />)
    expect(screen.getByText(/rango de año/i)).toBeInTheDocument()
  })

  it('muestra los valores de año inicio y fin', () => {
    render(<Sidebar open={true} />)
    expect(screen.getByText('2010')).toBeInTheDocument()
    expect(screen.getByText('2022')).toBeInTheDocument()
  })

  it('muestra los dos sliders de año', () => {
    render(<Sidebar open={true} />)
    const sliders = screen.getAllByRole('slider')
    expect(sliders).toHaveLength(2)
  })

  it('renderiza los labels de filtros cuando hay opciones', () => {
    render(<Sidebar open={true} />)
    expect(screen.getByText('Departamento')).toBeInTheDocument()
    expect(screen.getByText('Municipio')).toBeInTheDocument()
    expect(screen.getByText('Género')).toBeInTheDocument()
    expect(screen.getByText('Zona')).toBeInTheDocument()
    // "Estrato" aparece tanto en el label como en las opciones — usamos getAllByText
    expect(screen.getAllByText(/estrato/i).length).toBeGreaterThan(0)
    expect(screen.getByText('Tipo de colegio')).toBeInTheDocument()
  })

  it('muestra las opciones de departamento en el select', () => {
    render(<Sidebar open={true} />)
    expect(screen.getByText('Valle del Cauca')).toBeInTheDocument()
    expect(screen.getByText('Antioquia')).toBeInTheDocument()
  })

  it('muestra el botón de restablecer filtros', () => {
    render(<Sidebar open={true} />)
    expect(screen.getByRole('button', { name: /restablecer/i })).toBeInTheDocument()
  })
})

// ── Estado cargando (sin opciones) ───────────────────────────────────────────

describe('Sidebar — estado de carga', () => {
  it('muestra "Cargando filtros..." cuando opciones es undefined', async () => {
    const { useFiltrosOpciones } = await import('../../../hooks/useApi')
    ;(useFiltrosOpciones as ReturnType<typeof vi.fn>).mockReturnValueOnce({ data: undefined })
    render(<Sidebar open={true} />)
    expect(screen.getByText(/cargando filtros/i)).toBeInTheDocument()
  })
})

// ── Responsividad (HU-30) ─────────────────────────────────────────────────────

describe('Sidebar — responsividad HU-30', () => {
  it('tiene clase -translate-x-full cuando open=false', () => {
    const { container } = render(<Sidebar open={false} />)
    const aside = container.querySelector('aside')
    expect(aside?.className).toContain('-translate-x-full')
  })

  it('tiene clase translate-x-0 cuando open=true', () => {
    const { container } = render(<Sidebar open={true} />)
    const aside = container.querySelector('aside')
    expect(aside?.className).toContain('translate-x-0')
  })

  it('siempre tiene md:translate-x-0 independientemente de open', () => {
    const { container: c1 } = render(<Sidebar open={false} />)
    const { container: c2 } = render(<Sidebar open={true} />)
    expect(c1.querySelector('aside')?.className).toContain('md:translate-x-0')
    expect(c2.querySelector('aside')?.className).toContain('md:translate-x-0')
  })
})

// ── Tecla Escape ──────────────────────────────────────────────────────────────

describe('Sidebar — tecla Escape', () => {
  it('llama a onClose cuando se presiona Escape', () => {
    const onClose = vi.fn()
    const { container } = render(<Sidebar open={true} onClose={onClose} />)
    const aside = container.querySelector('aside')!
    fireEvent.keyDown(aside, { key: 'Escape', code: 'Escape' })
    expect(onClose).toHaveBeenCalledTimes(1)
  })

  it('no llama a onClose con otras teclas', () => {
    const onClose = vi.fn()
    const { container } = render(<Sidebar open={true} onClose={onClose} />)
    const aside = container.querySelector('aside')!
    fireEvent.keyDown(aside, { key: 'Enter' })
    fireEvent.keyDown(aside, { key: 'Tab' })
    expect(onClose).not.toHaveBeenCalled()
  })
})

// ── Botón reset ───────────────────────────────────────────────────────────────

describe('Sidebar — botón restablecer', () => {
  it('llama a resetFilters al hacer click', () => {
    render(<Sidebar open={true} />)
    fireEvent.click(screen.getByRole('button', { name: /restablecer/i }))
    expect(mockResetFilters).toHaveBeenCalledTimes(1)
  })
})

// ── Sliders de año ────────────────────────────────────────────────────────────

describe('Sidebar — sliders de año', () => {
  it('slider yearStart llama a setFilters con el nuevo valor', () => {
    render(<Sidebar open={true} />)
    const sliders = screen.getAllByRole('slider')
    fireEvent.change(sliders[0], { target: { value: '2015' } })
    expect(mockSetFilters).toHaveBeenCalledWith(expect.objectContaining({ yearStart: 2015 }))
  })

  it('slider yearEnd llama a setFilters con el nuevo valor', () => {
    render(<Sidebar open={true} />)
    const sliders = screen.getAllByRole('slider')
    fireEvent.change(sliders[1], { target: { value: '2020' } })
    expect(mockSetFilters).toHaveBeenCalledWith(expect.objectContaining({ yearEnd: 2020 }))
  })

  it('sliders tienen min=2010 y max=2022', () => {
    render(<Sidebar open={true} />)
    const sliders = screen.getAllByRole('slider')
    sliders.forEach((s) => {
      expect(s).toHaveAttribute('min', '2010')
      expect(s).toHaveAttribute('max', '2022')
    })
  })
})
