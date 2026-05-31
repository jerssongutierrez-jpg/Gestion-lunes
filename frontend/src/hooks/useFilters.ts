import { create } from 'zustand'

export interface FilterState {
  yearStart: number
  yearEnd: number
  departments: string[]
  municipalities: string[]
  genders: string[]
  zones: string[]
  strata: string[]
  schoolTypes: string[]
}

interface FilterStore extends FilterState {
  setFilters: (filters: Partial<FilterState>) => void
  resetFilters: () => void
  toQueryParams: () => Record<string, string | string[] | number>
}

const defaultFilters: FilterState = {
  yearStart: 2010,
  yearEnd: 2022,
  departments: [],
  municipalities: [],
  genders: [],
  zones: [],
  strata: [],
  schoolTypes: [],
}

export const useFilters = create<FilterStore>((set, get) => ({
  ...defaultFilters,
  setFilters: (filters) => set((state) => ({ ...state, ...filters })),
  resetFilters: () => set(defaultFilters),
  toQueryParams: () => {
    const s = get()
    const params: Record<string, string | string[] | number> = {
      year_start: s.yearStart,
      year_end: s.yearEnd,
    }
    if (s.departments.length)   params.departments = s.departments
    if (s.municipalities.length) params.municipalities = s.municipalities
    if (s.genders.length)       params.genders = s.genders
    if (s.zones.length)         params.zones = s.zones
    if (s.strata.length)        params.strata = s.strata
    if (s.schoolTypes.length)   params.school_types = s.schoolTypes
    return params
  },
}))
