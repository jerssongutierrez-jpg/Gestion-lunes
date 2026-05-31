import { useQuery } from '@tanstack/react-query'
import { useShallow } from 'zustand/react/shallow'
import api from '../lib/api'
import { useFilters, type FilterState } from './useFilters'
import type {
  KpisResponse,
  AnioValor,
  AnioAreaValor,
  DepartamentoData,
  InstitucionRanking,
  InstitucionComparar,
  InstitucionMejora,
  AreaPromedio,
  AreaVarianza,
  GeneroData,
  InternetBoxData,
  EducacionPadreData,
  ModeloProyeccionResponse,
  FiltrosOpciones,
} from '../lib/types'

// Helper: converts params to URLSearchParams (arrays → repeated params)
function toSearchParams(params: Record<string, string | string[] | number>) {
  const sp = new URLSearchParams()
  Object.entries(params).forEach(([k, v]) => {
    if (Array.isArray(v)) v.forEach((item) => sp.append(k, item))
    else sp.append(k, String(v))
  })
  return sp.toString()
}

// Selector de filtros con comparación shallow — evita el loop infinito de
// toQueryParams() que crea un nuevo objeto en cada render.
const filterSelector = (s: FilterState & { toQueryParams: () => Record<string, string | string[] | number> }) => ({
  yearStart: s.yearStart,
  yearEnd: s.yearEnd,
  departments: s.departments,
  municipalities: s.municipalities,
  genders: s.genders,
  zones: s.zones,
  strata: s.strata,
  schoolTypes: s.schoolTypes,
})

function buildParams(f: ReturnType<typeof filterSelector>): Record<string, string | string[] | number> {
  const p: Record<string, string | string[] | number> = {
    year_start: f.yearStart,
    year_end: f.yearEnd,
  }
  if (f.departments.length) p.departments = f.departments
  if (f.municipalities.length) p.municipalities = f.municipalities
  if (f.genders.length) p.genders = f.genders
  if (f.zones.length) p.zones = f.zones
  if (f.strata.length) p.strata = f.strata
  if (f.schoolTypes.length) p.school_types = f.schoolTypes
  return p
}

function useFilterParams() {
  const f = useFilters(useShallow(filterSelector))
  return buildParams(f)
}

export function useKpis() {
  const params = useFilterParams()
  return useQuery<KpisResponse>({
    queryKey: ['kpis', params],
    queryFn: () => api.get(`/kpis?${toSearchParams(params)}`).then((r) => r.data),
  })
}

export function useTendenciaGlobal() {
  const params = useFilterParams()
  return useQuery<AnioValor[]>({
    queryKey: ['tendencias-global', params],
    queryFn: () => api.get(`/tendencias/global?${toSearchParams(params)}`).then((r) => r.data),
  })
}

export function useTendenciaIngles() {
  const params = useFilterParams()
  return useQuery<AnioValor[]>({
    queryKey: ['tendencias-ingles', params],
    queryFn: () => api.get(`/tendencias/ingles?${toSearchParams(params)}`).then((r) => r.data),
  })
}

export function useTendenciaPorArea() {
  const params = useFilterParams()
  return useQuery<AnioAreaValor[]>({
    queryKey: ['tendencias-por-area', params],
    queryFn: () => api.get(`/tendencias/por-area?${toSearchParams(params)}`).then((r) => r.data),
  })
}

export function useGeografia() {
  const params = useFilterParams()
  return useQuery<DepartamentoData[]>({
    queryKey: ['geografia', params],
    queryFn: () => api.get(`/geografia/departamentos?${toSearchParams(params)}`).then((r) => r.data),
  })
}

export function useInstitucionesRanking(topN = 20) {
  const params = useFilterParams()
  return useQuery<InstitucionRanking[]>({
    queryKey: ['instituciones-ranking', params, topN],
    queryFn: () =>
      api.get(`/instituciones/ranking?top_n=${topN}&${toSearchParams(params)}`).then((r) => r.data),
  })
}

export function useInstitucionesComparar(nombre: string | null) {
  const params = useFilterParams()
  return useQuery<InstitucionComparar>({
    queryKey: ['instituciones-comparar', nombre, params],
    queryFn: () =>
      api
        .get(`/instituciones/comparar/${encodeURIComponent(nombre!)}?${toSearchParams(params)}`)
        .then((r) => r.data),
    enabled: !!nombre,
  })
}

export function useInstitucionesMejora(yearFrom: number, yearTo: number) {
  const params = useFilterParams()
  return useQuery<InstitucionMejora[]>({
    queryKey: ['instituciones-mejora', yearFrom, yearTo, params],
    queryFn: () =>
      api
        .get(`/instituciones/mejora?year_from=${yearFrom}&year_to=${yearTo}&${toSearchParams(params)}`)
        .then((r) => r.data),
  })
}

export function useAreaPromedios() {
  const params = useFilterParams()
  return useQuery<AreaPromedio[]>({
    queryKey: ['areas-promedios', params],
    queryFn: () => api.get(`/areas/promedios?${toSearchParams(params)}`).then((r) => r.data),
  })
}

export function useAreaVarianza() {
  const params = useFilterParams()
  return useQuery<AreaVarianza[]>({
    queryKey: ['areas-varianza', params],
    queryFn: () => api.get(`/areas/varianza?${toSearchParams(params)}`).then((r) => r.data),
  })
}

export function useAreaTendencias() {
  const params = useFilterParams()
  return useQuery<AnioAreaValor[]>({
    queryKey: ['areas-tendencias', params],
    queryFn: () => api.get(`/areas/tendencias?${toSearchParams(params)}`).then((r) => r.data),
  })
}

export function useEquidadGenero() {
  const params = useFilterParams()
  return useQuery<GeneroData[]>({
    queryKey: ['equidad-genero', params],
    queryFn: () => api.get(`/equidad/genero?${toSearchParams(params)}`).then((r) => r.data),
  })
}

export function useEquidadInternet() {
  const params = useFilterParams()
  return useQuery<InternetBoxData[]>({
    queryKey: ['equidad-internet', params],
    queryFn: () => api.get(`/equidad/internet?${toSearchParams(params)}`).then((r) => r.data),
  })
}

export function useEquidadEducacion() {
  const params = useFilterParams()
  return useQuery<EducacionPadreData[]>({
    queryKey: ['equidad-educacion', params],
    queryFn: () => api.get(`/equidad/educacion-padre?${toSearchParams(params)}`).then((r) => r.data),
  })
}

export function useModeloProyeccion() {
  const params = useFilterParams()
  return useQuery<ModeloProyeccionResponse>({
    queryKey: ['modelo-proyeccion', params],
    queryFn: () => api.get(`/modelo/proyeccion?${toSearchParams(params)}`).then((r) => r.data),
  })
}

export function useFiltrosOpciones() {
  return useQuery<FiltrosOpciones>({
    queryKey: ['filtros-opciones'],
    queryFn: () => api.get('/filtros/opciones').then((r) => r.data),
    staleTime: Infinity,
  })
}
