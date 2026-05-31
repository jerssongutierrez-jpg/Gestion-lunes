import { renderHook, act } from '@testing-library/react'
import { describe, it, expect, beforeEach } from 'vitest'
import { useFilters } from '../useFilters'

describe('useFilters', () => {
  beforeEach(() => {
    useFilters.getState().resetFilters()
  })

  it('tiene valores por defecto correctos', () => {
    const { result } = renderHook(() => useFilters())
    expect(result.current.yearStart).toBe(2010)
    expect(result.current.yearEnd).toBe(2022)
    expect(result.current.departments).toEqual([])
    expect(result.current.genders).toEqual([])
    expect(result.current.zones).toEqual([])
    expect(result.current.strata).toEqual([])
    expect(result.current.schoolTypes).toEqual([])
  })

  it('setFilters actualiza los filtros correctamente', () => {
    const { result } = renderHook(() => useFilters())
    act(() => {
      result.current.setFilters({ yearStart: 2015, departments: ['Valle'] })
    })
    expect(result.current.yearStart).toBe(2015)
    expect(result.current.departments).toEqual(['Valle'])
    expect(result.current.yearEnd).toBe(2022)
  })

  it('resetFilters vuelve a los valores por defecto', () => {
    const { result } = renderHook(() => useFilters())
    act(() => {
      result.current.setFilters({ yearStart: 2018, genders: ['M'] })
    })
    act(() => {
      result.current.resetFilters()
    })
    expect(result.current.yearStart).toBe(2010)
    expect(result.current.genders).toEqual([])
  })

  it('toQueryParams siempre incluye year_start y year_end', () => {
    const { result } = renderHook(() => useFilters())
    const params = result.current.toQueryParams()
    expect(params).toHaveProperty('year_start', 2010)
    expect(params).toHaveProperty('year_end', 2022)
  })

  it('toQueryParams incluye departments cuando están definidos', () => {
    const { result } = renderHook(() => useFilters())
    act(() => {
      result.current.setFilters({ departments: ['Antioquia', 'Valle'] })
    })
    const params = result.current.toQueryParams()
    expect(params.departments).toEqual(['Antioquia', 'Valle'])
  })

  it('toQueryParams NO incluye arrays vacíos', () => {
    const { result } = renderHook(() => useFilters())
    const params = result.current.toQueryParams()
    expect(params).not.toHaveProperty('departments')
    expect(params).not.toHaveProperty('genders')
    expect(params).not.toHaveProperty('zones')
  })
})
