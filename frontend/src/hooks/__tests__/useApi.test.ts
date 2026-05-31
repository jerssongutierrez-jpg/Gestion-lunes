/**
 * Tests de conexión frontend ↔ API.
 * Verifican que cada hook llama al endpoint correcto con los params correctos.
 */
import { describe, it, expect, vi, beforeEach } from 'vitest'
import { renderHook, waitFor } from '@testing-library/react'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import React from 'react'

// Mock axios instance ANTES de importar los hooks
vi.mock('../../lib/api', () => ({
  default: {
    get: vi.fn(),
    post: vi.fn(),
  },
}))

// Mock useFilters para evitar el loop infinito con Zustand + jsdom
// (toQueryParams() crea un objeto nuevo en cada render)
const mockParams: Record<string, string | string[] | number> = {
  year_start: 2010,
  year_end: 2022,
}

vi.mock('../useFilters', () => ({
  useFilters: vi.fn((selector: (s: unknown) => unknown) => {
    const arr = (v: unknown): string[] => (Array.isArray(v) ? v : [])
    const state = {
      yearStart: (mockParams.year_start as number) ?? 2010,
      yearEnd: (mockParams.year_end as number) ?? 2022,
      departments: arr(mockParams.departments),
      municipalities: arr(mockParams.municipalities),
      genders: arr(mockParams.genders),
      zones: arr(mockParams.zones),
      strata: arr(mockParams.strata),
      schoolTypes: arr(mockParams.school_types),
      toQueryParams: () => mockParams,
      setFilters: vi.fn(),
      resetFilters: vi.fn(),
    }
    return selector ? selector(state) : state
  }),
}))

import api from '../../lib/api'
import {
  useKpis,
  useTendenciaGlobal,
  useTendenciaIngles,
  useGeografia,
  useInstitucionesComparar,
  useInstitucionesRanking,
  useFiltrosOpciones,
  useAreaPromedios,
  useEquidadGenero,
  useModeloProyeccion,
} from '../useApi'

const mockedGet = api.get as ReturnType<typeof vi.fn>
const mockedPost = api.post as ReturnType<typeof vi.fn>

function wrapper({ children }: { children: React.ReactNode }) {
  const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } })
  return React.createElement(QueryClientProvider, { client: qc }, children)
}

beforeEach(() => {
  vi.clearAllMocks()
  // Resetear params a default
  Object.keys(mockParams).forEach(k => delete mockParams[k])
  mockParams.year_start = 2010
  mockParams.year_end = 2022
})

// ── useKpis ──────────────────────────────────────────────────────────────────

describe('useKpis', () => {
  it('llama a GET /kpis con year_start y year_end', async () => {
    mockedGet.mockResolvedValue({ data: { total_estudiantes: 5720733, promedio_global: 253.4, anio_min: 2010, anio_max: 2022, total_instituciones: 11541 } })
    renderHook(() => useKpis(), { wrapper })
    await waitFor(() => expect(mockedGet).toHaveBeenCalled())
    const url: string = mockedGet.mock.calls[0][0]
    expect(url).toContain('/kpis')
    expect(url).toContain('year_start=2010')
    expect(url).toContain('year_end=2022')
  })

  it('incluye departments cuando el store los tiene', async () => {
    mockParams.departments = ['Valle', 'Antioquia']
    mockedGet.mockResolvedValue({ data: {} })
    renderHook(() => useKpis(), { wrapper })
    await waitFor(() => expect(mockedGet).toHaveBeenCalled())
    const url: string = mockedGet.mock.calls[0][0]
    expect(url).toContain('departments=Valle')
    expect(url).toContain('departments=Antioquia')
  })

  it('NO incluye genders cuando el array está vacío', async () => {
    mockedGet.mockResolvedValue({ data: {} })
    renderHook(() => useKpis(), { wrapper })
    await waitFor(() => expect(mockedGet).toHaveBeenCalled())
    const url: string = mockedGet.mock.calls[0][0]
    expect(url).not.toContain('genders')
  })
})

// ── useTendenciaGlobal ───────────────────────────────────────────────────────

describe('useTendenciaGlobal', () => {
  it('llama a GET /tendencias/global', async () => {
    mockedGet.mockResolvedValue({ data: [{ anio: 2014, promedio: 248.5 }] })
    renderHook(() => useTendenciaGlobal(), { wrapper })
    await waitFor(() => expect(mockedGet).toHaveBeenCalled())
    expect(mockedGet.mock.calls[0][0]).toContain('/tendencias/global')
  })
})

// ── useTendenciaIngles ───────────────────────────────────────────────────────

describe('useTendenciaIngles', () => {
  it('llama a GET /tendencias/ingles', async () => {
    mockedGet.mockResolvedValue({ data: [] })
    renderHook(() => useTendenciaIngles(), { wrapper })
    await waitFor(() => expect(mockedGet).toHaveBeenCalled())
    expect(mockedGet.mock.calls[0][0]).toContain('/tendencias/ingles')
  })
})

// ── useGeografia ─────────────────────────────────────────────────────────────

describe('useGeografia', () => {
  it('llama a GET /geografia/departamentos', async () => {
    mockedGet.mockResolvedValue({ data: [] })
    renderHook(() => useGeografia(), { wrapper })
    await waitFor(() => expect(mockedGet).toHaveBeenCalled())
    expect(mockedGet.mock.calls[0][0]).toContain('/geografia/departamentos')
  })
})

// ── useInstitucionesRanking ──────────────────────────────────────────────────

describe('useInstitucionesRanking', () => {
  it('llama a GET /instituciones/ranking con top_n', async () => {
    mockedGet.mockResolvedValue({ data: [] })
    renderHook(() => useInstitucionesRanking(15), { wrapper })
    await waitFor(() => expect(mockedGet).toHaveBeenCalled())
    const url: string = mockedGet.mock.calls[0][0]
    expect(url).toContain('/instituciones/ranking')
    expect(url).toContain('top_n=15')
  })
})

// ── useInstitucionesComparar ─────────────────────────────────────────────────

describe('useInstitucionesComparar', () => {
  it('NO llama a la API cuando nombre es null', async () => {
    mockedGet.mockResolvedValue({ data: {} })
    renderHook(() => useInstitucionesComparar(null), { wrapper })
    await new Promise(r => setTimeout(r, 150))
    expect(mockedGet).not.toHaveBeenCalled()
  })

  it('llama a la API con el nombre en la URL cuando está definido', async () => {
    mockedGet.mockResolvedValue({ data: { institucion: [], nacional: [] } })
    renderHook(() => useInstitucionesComparar('Colegio San José'), { wrapper })
    await waitFor(() => expect(mockedGet).toHaveBeenCalled())
    const url: string = mockedGet.mock.calls[0][0]
    expect(url).toContain('/instituciones/comparar/')
  })
})

// ── useAreaPromedios ─────────────────────────────────────────────────────────

describe('useAreaPromedios', () => {
  it('llama a GET /areas/promedios', async () => {
    mockedGet.mockResolvedValue({ data: [] })
    renderHook(() => useAreaPromedios(), { wrapper })
    await waitFor(() => expect(mockedGet).toHaveBeenCalled())
    expect(mockedGet.mock.calls[0][0]).toContain('/areas/promedios')
  })
})

// ── useEquidadGenero ─────────────────────────────────────────────────────────

describe('useEquidadGenero', () => {
  it('llama a GET /equidad/genero', async () => {
    mockedGet.mockResolvedValue({ data: [] })
    renderHook(() => useEquidadGenero(), { wrapper })
    await waitFor(() => expect(mockedGet).toHaveBeenCalled())
    expect(mockedGet.mock.calls[0][0]).toContain('/equidad/genero')
  })
})

// ── useModeloProyeccion ──────────────────────────────────────────────────────

describe('useModeloProyeccion', () => {
  it('llama a GET /modelo/proyeccion', async () => {
    mockedGet.mockResolvedValue({ data: { historico: [], proyeccion: [], metricas: {}, pred_2026: 260 } })
    renderHook(() => useModeloProyeccion(), { wrapper })
    await waitFor(() => expect(mockedGet).toHaveBeenCalled())
    expect(mockedGet.mock.calls[0][0]).toContain('/modelo/proyeccion')
  })
})

// ── useFiltrosOpciones ───────────────────────────────────────────────────────

describe('useFiltrosOpciones', () => {
  it('llama a GET /filtros/opciones', async () => {
    mockedGet.mockResolvedValue({ data: { departments: [], municipalities: [], strata: [], zones: [], school_types: [], genders: [], years: [] } })
    renderHook(() => useFiltrosOpciones(), { wrapper })
    await waitFor(() => expect(mockedGet).toHaveBeenCalled())
    expect(mockedGet.mock.calls[0][0]).toContain('/filtros/opciones')
  })
})

// ── Serialización de arrays en query string ──────────────────────────────────

describe('serialización de arrays en URL', () => {
  it('arrays se repiten como params individuales (formato ?k=v1&k=v2)', async () => {
    mockParams.genders = ['M', 'F']
    mockParams.zones = ['URBANO']
    mockedGet.mockResolvedValue({ data: {} })
    renderHook(() => useKpis(), { wrapper })
    await waitFor(() => expect(mockedGet).toHaveBeenCalled())
    const url: string = mockedGet.mock.calls[0][0]
    expect(url).toContain('genders=M')
    expect(url).toContain('genders=F')
    expect(url).toContain('zones=URBANO')
  })
})
