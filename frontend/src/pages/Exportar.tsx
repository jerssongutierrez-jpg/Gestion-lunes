import { useKpis } from '../hooks/useApi'
import { useFilters } from '../hooks/useFilters'
import SectionHeader from '../components/ui/SectionHeader'
import Banner from '../components/ui/Banner'
import KpiGrid from '../components/ui/KpiGrid'

function buildExportUrl(
  endpoint: string,
  params: Record<string, string | string[] | number>
): string {
  const sp = new URLSearchParams()
  Object.entries(params).forEach(([k, v]) => {
    if (Array.isArray(v)) v.forEach((item) => sp.append(k, item))
    else sp.append(k, String(v))
  })
  return `/api/exportar/${endpoint}?${sp.toString()}`
}

interface ExportCardProps {
  title: string
  description: string
  detail: string
  format: string
  endpoint: string
  params: Record<string, string | string[] | number>
  accent: string
}

function ExportCard({ title, description, detail, format, endpoint, params, accent }: ExportCardProps) {
  const handleDownload = () => {
    window.open(buildExportUrl(endpoint, params), '_blank')
  }

  return (
    <div className="border border-[#3c494a] bg-[#1a2121] p-6 flex flex-col gap-4">
      <div>
        <p
          className="text-label-caps uppercase tracking-[0.05em] mb-2"
          style={{ color: accent }}
        >
          {format}
        </p>
        <h3 className="text-headline-md font-sans text-[#dde4e3] mb-2">{title}</h3>
        <p className="text-body-md text-[#bac9c9]">{description}</p>
        <p className="text-data-sm font-mono text-[#859394] mt-2">{detail}</p>
      </div>
      <button
        onClick={handleDownload}
        className="mt-auto px-4 py-2 border text-label-caps font-sans uppercase tracking-[0.05em] transition-colors duration-150 hover:text-[#0e1515]"
        style={{
          borderColor: accent,
          color: accent,
        }}
        onMouseEnter={(e) => {
          ;(e.currentTarget as HTMLButtonElement).style.backgroundColor = accent
          ;(e.currentTarget as HTMLButtonElement).style.color = '#0e1515'
        }}
        onMouseLeave={(e) => {
          ;(e.currentTarget as HTMLButtonElement).style.backgroundColor = 'transparent'
          ;(e.currentTarget as HTMLButtonElement).style.color = accent
        }}
      >
        Descargar {format}
      </button>
    </div>
  )
}

export default function Exportar() {
  const filters = useFilters()
  const { data: kpis, isLoading } = useKpis()

  const params = filters.toQueryParams()

  // Human-readable filter summary
  const filterSummary: string[] = []
  if (filters.yearStart || filters.yearEnd) {
    filterSummary.push(`Años: ${filters.yearStart} – ${filters.yearEnd}`)
  }
  if (filters.departments.length) {
    filterSummary.push(`Departamentos: ${filters.departments.join(', ')}`)
  }
  if (filters.municipalities.length) {
    filterSummary.push(`Municipios: ${filters.municipalities.join(', ')}`)
  }
  if (filters.genders.length) {
    filterSummary.push(`Género: ${filters.genders.join(', ')}`)
  }
  if (filters.zones.length) {
    filterSummary.push(`Zona: ${filters.zones.join(', ')}`)
  }
  if (filters.strata.length) {
    filterSummary.push(`Estrato: ${filters.strata.join(', ')}`)
  }
  if (filters.schoolTypes.length) {
    filterSummary.push(`Tipo de colegio: ${filters.schoolTypes.join(', ')}`)
  }

  const kpiItems = [
    {
      label: 'Total estudiantes',
      value: kpis ? kpis.total_estudiantes.toLocaleString('es-CO') : '—',
    },
    {
      label: 'Promedio global',
      value: kpis?.promedio_global != null ? kpis.promedio_global.toFixed(1) : 'N/D',
    },
    {
      label: 'Rango de años',
      value: kpis ? `${kpis.anio_min} – ${kpis.anio_max}` : '—',
    },
    {
      label: 'Instituciones',
      value: kpis ? kpis.total_instituciones.toLocaleString('es-CO') : '—',
    },
  ]

  return (
    <div>
      <h1 className="text-headline-lg font-sans text-[#55eff4] mb-2">Exportar datos</h1>
      <p className="text-body-md text-[#bac9c9] mb-6">
        Descargá los datos filtrados en el formato que necesitás.
      </p>

      <Banner variant="info" title="Filtros activos">
        {filterSummary.length > 0 ? (
          <ul className="space-y-1">
            {filterSummary.map((f) => (
              <li key={f} className="font-mono text-sm">
                {f}
              </li>
            ))}
          </ul>
        ) : (
          <span>Sin filtros adicionales — exportando datos completos del período seleccionado.</span>
        )}
      </Banner>

      <SectionHeader title="Formatos disponibles" subtitle="Todos los archivos respetan los filtros activos del sidebar" />

      <div className="grid grid-cols-1 md:grid-cols-3 gap-6 mb-8">
        <ExportCard
          title="Datos tabulares"
          description="Exportá el dataset filtrado en formato CSV para análisis en Excel, Python o R."
          detail="Incluye todas las columnas disponibles: año, departamento, municipio, institución, género, zona, puntajes por área y global."
          format="CSV"
          endpoint="csv"
          params={params}
          accent="#55eff4"
        />
        <ExportCard
          title="Informe multi-hoja"
          description="Workbook Excel con tres hojas: tendencias, geografía e instituciones."
          detail="Formato .xlsx · 3 hojas: Resumen, Tendencias por año, Ranking institucional."
          format="Excel"
          endpoint="excel"
          params={params}
          accent="#4edea3"
        />
        <ExportCard
          title="Informe ejecutivo"
          description="PDF con gráficas y hallazgos automáticos del período filtrado."
          detail="Incluye KPIs, tendencia global, distribución geográfica y ranking de instituciones."
          format="PDF"
          endpoint="pdf"
          params={params}
          accent="#ffd1a5"
        />
      </div>

      <SectionHeader title="Resumen del período exportado" />
      {isLoading ? (
        <p className="text-body-md text-[#bac9c9]">Cargando métricas...</p>
      ) : (
        <KpiGrid items={kpiItems} />
      )}
    </div>
  )
}
