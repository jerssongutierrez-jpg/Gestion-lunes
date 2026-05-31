import { useFiltrosOpciones } from '../../hooks/useApi'
import { useFilters } from '../../hooks/useFilters'

function FilterSelect({
  label,
  icon,
  options,
  value,
  onChange,
}: {
  label: string
  icon: string
  options: string[]
  value: string[]
  onChange: (v: string[]) => void
}) {
  const toggle = (opt: string) =>
    onChange(value.includes(opt) ? value.filter((v) => v !== opt) : [...value, opt])

  return (
    <div className="px-4 py-3 border-b border-[#3c494a]">
      <div className="flex items-center justify-between mb-2">
        <div className="flex items-center gap-2">
          <span className="material-symbols-outlined text-[#bac9c9]" style={{ fontSize: '18px' }}>
            {icon}
          </span>
          <span className="text-label-caps font-sans uppercase tracking-[0.05em] text-[#bac9c9]">
            {label}
          </span>
        </div>
        {value.length > 0 && (
          <button
            onClick={() => onChange([])}
            className="text-[10px] font-mono text-[#55eff4] hover:text-[#dde4e3] transition-color duration-150"
            aria-label={`Limpiar ${label}`}
          >
            {value.length} selec. ×
          </button>
        )}
      </div>

      <div className="max-h-28 overflow-y-auto flex flex-col">
        {options.length === 0 ? (
          <span className="text-[11px] font-mono text-[#3c494a] px-2 py-1">Sin opciones</span>
        ) : (
          options.map((opt) => {
            const checked = value.includes(opt)
            return (
              <label
                key={opt}
                className={`flex items-center gap-2 px-2 py-[5px] cursor-pointer transition-background duration-100 ${
                  checked
                    ? 'bg-[rgba(85,239,244,0.08)] text-[#55eff4]'
                    : 'text-[#bac9c9] hover:bg-[#242b2b] hover:text-[#dde4e3]'
                }`}
              >
                <input
                  type="checkbox"
                  checked={checked}
                  onChange={() => toggle(opt)}
                  className="accent-[#55eff4] w-3 h-3 shrink-0"
                />
                <span className="text-[11px] font-mono truncate">{opt}</span>
              </label>
            )
          })
        )}
      </div>
    </div>
  )
}

export default function Sidebar({ open, onClose }: { open?: boolean; onClose?: () => void }) {
  const { data: opciones } = useFiltrosOpciones()
  const {
    yearStart,
    yearEnd,
    departments,
    municipalities,
    genders,
    zones,
    strata,
    schoolTypes,
    setFilters,
    resetFilters,
  } = useFilters()

  return (
    <aside
      className={`fixed left-0 top-16 h-[calc(100vh-64px)] w-60 z-40 flex flex-col bg-[#1a2121] border-r border-[#3c494a] overflow-y-auto
        transition-transform duration-200
        ${open ? 'translate-x-0' : '-translate-x-full'}
        md:translate-x-0`}
      onClick={(e) => e.stopPropagation()}
      onKeyDown={(e) => e.key === 'Escape' && onClose?.()}
    >
      {/* Header */}
      <div className="px-4 py-4 border-b border-[#3c494a]">
        <div className="flex items-center gap-2 mb-1">
          <span className="material-symbols-outlined text-[#4edea3]" style={{ fontSize: '18px' }}>
            tune
          </span>
          <span className="text-headline-md font-sans text-[#dde4e3]">Filtros</span>
        </div>
        <p className="text-label-caps font-sans uppercase tracking-[0.05em] text-[#bac9c9] opacity-60">
          Parámetros analíticos
        </p>
      </div>

      {/* Year range */}
      <div className="px-4 py-3 border-b border-[#3c494a]">
        <div className="flex items-center gap-2 mb-2">
          <span className="material-symbols-outlined text-[#bac9c9]" style={{ fontSize: '18px' }}>
            calendar_today
          </span>
          <label className="text-label-caps font-sans uppercase tracking-[0.05em] text-[#bac9c9]">
            Rango de año
          </label>
        </div>
        <div className="flex justify-between text-data-sm font-mono text-[#55eff4] mb-1">
          <span>{yearStart}</span>
          <span>{yearEnd}</span>
        </div>
        <input
          type="range"
          min={2010}
          max={2022}
          value={yearStart}
          onChange={(e) => {
            const val = Number(e.target.value)
            if (val <= yearEnd) setFilters({ yearStart: val })
          }}
          className="w-full mb-1"
          aria-label="Año inicio"
        />
        <input
          type="range"
          min={2010}
          max={2022}
          value={yearEnd}
          onChange={(e) => {
            const val = Number(e.target.value)
            if (val >= yearStart) setFilters({ yearEnd: val })
          }}
          className="w-full"
          aria-label="Año fin"
        />
      </div>

      {/* Dynamic filters from API */}
      {opciones ? (
        <>
          <FilterSelect
            label="Departamento"
            icon="map"
            options={opciones.departments}
            value={departments}
            onChange={(v) => setFilters({ departments: v, municipalities: [] })}
          />
          <FilterSelect
            label="Municipio"
            icon="location_on"
            options={
              departments.length > 0
                ? departments.flatMap((d) => opciones.municipalities_by_department[d] ?? [])
                : opciones.municipalities
            }
            value={municipalities}
            onChange={(v) => setFilters({ municipalities: v })}
          />
          <FilterSelect
            label="Género"
            icon="group"
            options={opciones.genders}
            value={genders}
            onChange={(v) => setFilters({ genders: v })}
          />
          <FilterSelect
            label="Zona"
            icon="terrain"
            options={opciones.zones}
            value={zones}
            onChange={(v) => setFilters({ zones: v })}
          />
          <FilterSelect
            label="Estrato"
            icon="layers"
            options={opciones.strata}
            value={strata}
            onChange={(v) => setFilters({ strata: v })}
          />
          <FilterSelect
            label="Tipo de colegio"
            icon="school"
            options={opciones.school_types}
            value={schoolTypes}
            onChange={(v) => setFilters({ schoolTypes: v })}
          />
        </>
      ) : (
        <div className="px-4 py-3 text-data-sm font-mono text-[#bac9c9] opacity-60">
          Cargando filtros...
        </div>
      )}

      {/* Reset button */}
      <div className="mt-auto p-4 border-t border-[#3c494a]">
        <button
          onClick={resetFilters}
          className="w-full py-2 bg-[#4edea3] text-[#003824] text-label-caps font-sans uppercase tracking-[0.05em] hover:opacity-90 transition-opacity duration-150 active:scale-[0.98]"
          style={{ borderRadius: '2px' }}
        >
          Restablecer filtros
        </button>
      </div>
    </aside>
  )
}
