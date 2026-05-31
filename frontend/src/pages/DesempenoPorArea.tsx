import { useState, useMemo } from 'react'
import {
  useAreaPromedios,
  useAreaVarianza,
  useAreaTendencias,
  useInstitucionesRanking,
  useInstitucionesComparar,
  useTendenciaGlobal,
} from '../hooks/useApi'
import { useFilters } from '../hooks/useFilters'
import SectionHeader from '../components/ui/SectionHeader'
import Banner from '../components/ui/Banner'
import PlotlyChart from '../components/charts/PlotlyChart'
import DataTable from '../components/ui/DataTable'

const AREA_COLORS: Record<string, string> = {
  matematicas: '#55eff4',
  lectura: '#4edea3',
  ingles: '#ffd1a5',
  sociales: '#ffb4ab',
  naturales: '#27d2d7',
  global: '#38dbe0',
}

export default function DesempenoPorArea() {
  const { data: promedios, isLoading: pLoading, error: pError } = useAreaPromedios()
  const { data: varianza } = useAreaVarianza()
  const { data: tendencias } = useAreaTendencias()
  const { data: rankingInst } = useInstitucionesRanking(500)
  const { data: tendGlobal } = useTendenciaGlobal()
  const yearStart = useFilters((s) => s.yearStart)

  const [instSearch, setInstSearch] = useState('')
  const [instSelected, setInstSelected] = useState<string | null>(null)
  const { data: instComparar, isLoading: instCLoading } = useInstitucionesComparar(instSelected)

  const areas = useMemo(
    () => (promedios ?? []).filter((a) => a.area !== 'Global'),
    [promedios]
  )

  const instResults = useMemo(() => {
    if (!instSearch.trim()) return []
    const q = instSearch.toLowerCase()
    return (rankingInst ?? []).filter((r) => r.nombre.toLowerCase().includes(q)).slice(0, 20)
  }, [rankingInst, instSearch])

  if (pLoading) {
    return (
      <div className="flex items-center justify-center h-64">
        <p className="text-body-md text-[#bac9c9]">Cargando datos por área...</p>
      </div>
    )
  }

  if (pError) {
    return (
      <Banner variant="warning" title="Error al cargar datos">
        No se pudo conectar con el backend.
      </Banner>
    )
  }

  const maxArea = areas.reduce((best, a) => (a.promedio > best.promedio ? a : best), areas[0] ?? { area: '', promedio: 0 })
  const minArea = areas.reduce((worst, a) => (a.promedio < worst.promedio ? a : worst), areas[0] ?? { area: '', promedio: 0 })
  const brecha = areas.length >= 2 ? (maxArea.promedio - minArea.promedio).toFixed(1) : '—'

  // Radar data (exclude Global)
  const radarData = [
    {
      type: 'scatterpolar' as const,
      r: areas.map((a) => a.promedio),
      theta: areas.map((a) => a.area),
      fill: 'toself' as const,
      fillcolor: 'rgba(85,239,244,0.15)',
      line: { color: '#55eff4', width: 2 },
      name: 'Promedio por área',
    },
  ]

  // Area tendencias mini-charts
  const areaNames = [...new Set((tendencias ?? []).map((d) => d.area))].filter((a) => a !== 'Global')

  // Varianza bars
  const varFilt = (varianza ?? []).filter((v) => v.area !== 'Global')

  // Inst comparison data: use tendGlobal for national baseline
  const globalFilt = (tendGlobal ?? []).filter((d) => d.anio >= 2014)

  const instCompareData =
    instComparar
      ? [
          {
            type: 'scatter' as const,
            mode: 'lines+markers' as const,
            name: instSelected ?? 'Institución',
            x: instComparar.institucion.map((d) => d.anio),
            y: instComparar.institucion.map((d) => d.promedio),
            line: { color: '#55eff4', width: 2 },
            marker: { color: '#55eff4', size: 6 },
          },
          {
            type: 'scatter' as const,
            mode: 'lines' as const,
            name: 'Promedio nacional',
            x: instComparar.nacional.map((d) => d.anio),
            y: instComparar.nacional.map((d) => d.promedio),
            line: { color: '#4edea3', width: 2, dash: 'dash' as const },
          },
        ]
      : null

  const diffRows =
    instComparar
      ? instComparar.institucion.map((row) => {
          const nac = instComparar.nacional.find((n) => n.anio === row.anio)
          return {
            anio: row.anio,
            inst: row.promedio.toFixed(1),
            nac: nac ? nac.promedio.toFixed(1) : '—',
            diff: nac ? (row.promedio - nac.promedio).toFixed(1) : '—',
          } as Record<string, unknown>
        })
      : []

  return (
    <div>
      <h1 className="text-headline-lg font-sans text-[#55eff4] mb-2">Análisis por área evaluada</h1>
      <p className="text-body-md text-[#bac9c9] mb-6">
        Rendimiento en cada materia del examen Saber 11.
      </p>

      {yearStart < 2014 && (
        <Banner variant="warning" title="Datos pre-2014 incluidos en filtro">
          El análisis de áreas utiliza únicamente registros con puntaje global válido (desde 2014).
        </Banner>
      )}

      {/* Radar + KPIs */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6 mb-8">
        <div className="lg:col-span-2 border border-[#3c494a] bg-[#1a2121] p-6">
          <p className="text-label-caps text-[#bac9c9] uppercase tracking-[0.05em] mb-4">
            Perfil por área
          </p>
          <PlotlyChart
            data={radarData}
            layout={{
              height: 360,
              polar: {
                radialaxis: {
                  visible: true,
                  gridcolor: '#3c494a',
                  tickfont: { size: 10, color: '#bac9c9', family: 'Geist Mono' },
                },
                angularaxis: {
                  tickfont: { size: 11, color: '#dde4e3', family: 'Geist Sans' },
                },
                bgcolor: '#1a2121',
              },
              showlegend: false,
            }}
          />
        </div>

        <div className="border border-[#3c494a] bg-[#1a2121] p-6 flex flex-col gap-4">
          <p className="text-label-caps text-[#bac9c9] uppercase tracking-[0.05em]">
            Indicadores clave
          </p>
          <div className="border-b border-[#3c494a] pb-4">
            <p className="text-label-caps text-[#bac9c9] uppercase tracking-[0.05em] mb-1">
              Mayor promedio
            </p>
            <p className="text-data-lg font-mono text-[#4edea3]">{maxArea.area}</p>
            <p className="text-data-sm font-mono text-[#55eff4]">{maxArea.promedio.toFixed(1)}</p>
          </div>
          <div className="border-b border-[#3c494a] pb-4">
            <p className="text-label-caps text-[#bac9c9] uppercase tracking-[0.05em] mb-1">
              Menor promedio
            </p>
            <p className="text-data-lg font-mono text-[#ffb4ab]">{minArea.area}</p>
            <p className="text-data-sm font-mono text-[#55eff4]">{minArea.promedio.toFixed(1)}</p>
          </div>
          <div>
            <p className="text-label-caps text-[#bac9c9] uppercase tracking-[0.05em] mb-1">
              Brecha
            </p>
            <p className="text-data-lg font-mono text-[#ffd1a5]">{brecha} pts</p>
          </div>
        </div>
      </div>

      {/* Mini trend charts */}
      {areaNames.length > 0 && (
        <>
          <SectionHeader
            title="Tendencia histórica por área"
            subtitle="Evolución de cada materia desde 2014"
          />
          <div className="grid grid-cols-2 lg:grid-cols-5 gap-4 mb-8">
            {areaNames.slice(0, 5).map((area) => {
              const areaData = (tendencias ?? [])
                .filter((d) => d.area === area && d.anio >= 2014)
                .sort((a, b) => a.anio - b.anio)
              const color = AREA_COLORS[area] ?? '#55eff4'
              return (
                <div key={area} className="border border-[#3c494a] bg-[#1a2121] p-4">
                  <p className="text-[9px] text-[#bac9c9] uppercase tracking-[0.05em] mb-2 truncate font-bold">
                    {area}
                  </p>
                  <PlotlyChart
                    data={[
                      {
                        type: 'scatter',
                        mode: 'lines',
                        x: areaData.map((d) => d.anio),
                        y: areaData.map((d) => d.promedio),
                        line: { color, width: 2 },
                        showlegend: false,
                      },
                    ]}
                    layout={{
                      height: 140,
                      margin: { l: 32, r: 8, t: 8, b: 24 },
                      xaxis: { dtick: 3, tickfont: { size: 9 } },
                      yaxis: { tickfont: { size: 9 } },
                      showlegend: false,
                    }}
                    config={{ displayModeBar: false }}
                  />
                </div>
              )
            })}
          </div>
        </>
      )}

      {/* Histograma promedio + promedios */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6 mb-8">
        <div className="border border-[#3c494a] bg-[#1a2121] p-6">
          <p className="text-label-caps text-[#bac9c9] uppercase tracking-[0.05em] mb-4">
            Promedio por área
          </p>
          <PlotlyChart
            data={[
              {
                type: 'bar',
                x: areas.map((a) => a.area),
                y: areas.map((a) => a.promedio),
                marker: {
                  color: areas.map((a) => AREA_COLORS[a.area] ?? '#55eff4'),
                },
                text: areas.map((a) => a.promedio.toFixed(1)),
                textposition: 'outside',
              },
            ]}
            layout={{
              height: 300,
              yaxis: { title: { text: 'Promedio' } },
              xaxis: { tickangle: -20 },
              showlegend: false,
            }}
          />
        </div>

        <div className="border border-[#3c494a] bg-[#1a2121] p-6">
          <p className="text-label-caps text-[#bac9c9] uppercase tracking-[0.05em] mb-4">
            Evolución global (referencia 2014+)
          </p>
          <PlotlyChart
            data={[
              {
                type: 'scatter',
                mode: 'lines+markers',
                name: 'Global',
                x: globalFilt.map((d) => d.anio),
                y: globalFilt.map((d) => d.promedio),
                fill: 'tozeroy',
                fillcolor: 'rgba(85,239,244,0.06)',
                line: { color: '#55eff4', width: 2 },
                marker: { color: '#55eff4', size: 5 },
              },
            ]}
            layout={{
              height: 300,
              xaxis: { title: { text: 'Año' }, dtick: 1 },
              yaxis: { title: { text: 'Promedio' } },
              showlegend: false,
            }}
          />
          <p className="text-[10px] text-[#bac9c9] mt-2">
            Nota: distribución individual de niveles A/A-/B/C no disponible en este endpoint.
          </p>
        </div>
      </div>

      {/* Varianza */}
      {varFilt.length > 0 && (
        <>
          <SectionHeader
            title="Varianza entre instituciones"
            subtitle="Dispersión del rendimiento por área — mayor varianza indica mayor desigualdad"
          />
          <div className="border border-[#3c494a] bg-[#1a2121] p-6 mb-8">
            <PlotlyChart
              data={[
                {
                  type: 'bar',
                  orientation: 'h',
                  x: varFilt.map((v) => v.varianza),
                  y: varFilt.map((v) => v.area),
                  marker: { color: '#ffd1a5' },
                  text: varFilt.map((v) => v.varianza.toFixed(1)),
                  textposition: 'outside',
                },
              ]}
              layout={{
                height: 280,
                margin: { l: 140, r: 60, t: 20, b: 40 },
                xaxis: { title: { text: 'Varianza' } },
                yaxis: { automargin: true },
              }}
            />
          </div>
        </>
      )}

      {/* Vista docente */}
      <SectionHeader title="Vista docente" subtitle="Comparar una institución con el promedio nacional por año" />
      <Banner variant="info" title="Para docentes e investigadores">
        Buscá tu institución para ver cómo se compara con el promedio nacional en cada año.
      </Banner>
      <div className="border border-[#3c494a] bg-[#1a2121] p-6 mb-8">
        <div className="mb-4">
          <label className="block text-label-caps text-[#bac9c9] uppercase tracking-[0.05em] mb-2">
            Buscar institución
          </label>
          <input
            type="text"
            value={instSearch}
            onChange={(e) => { setInstSearch(e.target.value); setInstSelected(null) }}
            placeholder="Nombre de la institución..."
            className="w-full bg-[#242b2b] border border-[#3c494a] text-[#dde4e3] font-mono text-sm px-3 py-2 focus:outline-none focus:border-[#55eff4] transition-colors duration-150 placeholder:text-[#3c494a]"
          />
        </div>

        {instResults.length > 0 && !instSelected && (
          <div className="mb-4">
            <select
              size={Math.min(instResults.length, 5)}
              onChange={(e) => setInstSelected(e.target.value)}
              className="w-full bg-[#242b2b] border border-[#3c494a] text-[#dde4e3] font-mono text-sm px-3 py-1 focus:outline-none focus:border-[#55eff4]"
            >
              {instResults.map((r) => (
                <option key={r.nombre} value={r.nombre}>
                  {r.nombre} — {r.municipio}
                </option>
              ))}
            </select>
          </div>
        )}

        {instSelected && (
          <div className="mb-4 flex items-center gap-3">
            <span className="text-body-md text-[#dde4e3] font-mono">{instSelected}</span>
            <button
              onClick={() => { setInstSelected(null); setInstSearch('') }}
              className="text-label-caps text-[#ffb4ab] uppercase tracking-[0.05em] hover:text-[#dde4e3] transition-colors duration-150"
            >
              Limpiar
            </button>
          </div>
        )}

        {instCLoading && instSelected && (
          <p className="text-body-md text-[#bac9c9]">Cargando comparación...</p>
        )}

        {instCompareData && instSelected && (
          <>
            <PlotlyChart
              data={instCompareData}
              layout={{
                height: 300,
                xaxis: { title: { text: 'Año' }, dtick: 1 },
                yaxis: { title: { text: 'Promedio' } },
              }}
            />
            <div className="mt-4">
              <DataTable
                columns={[
                  { key: 'anio', label: 'Año' },
                  { key: 'inst', label: 'Institución' },
                  { key: 'nac', label: 'Nacional' },
                  {
                    key: 'diff',
                    label: 'Diferencia',
                    render: (v) => {
                      const n = parseFloat(String(v))
                      return (
                        <span className={n >= 0 ? 'text-[#4edea3]' : 'text-[#ffb4ab]'}>
                          {n >= 0 ? '+' : ''}{String(v)}
                        </span>
                      )
                    },
                  },
                ]}
                rows={diffRows}
              />
            </div>
          </>
        )}

        {!instSelected && instResults.length === 0 && (
          <p className="text-body-md text-[#bac9c9]">
            Escribí el nombre de una institución para ver su comparativa.
          </p>
        )}
      </div>
    </div>
  )
}
