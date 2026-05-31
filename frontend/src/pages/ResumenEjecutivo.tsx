import { useTendenciaGlobal, useKpis, useInstitucionesRanking } from '../hooks/useApi'
import { useFilters } from '../hooks/useFilters'
import KpiGrid from '../components/ui/KpiGrid'
import Banner from '../components/ui/Banner'
import SectionHeader from '../components/ui/SectionHeader'
import DataTable from '../components/ui/DataTable'
import PlotlyChart from '../components/charts/PlotlyChart'

function LoadingState() {
  return (
    <div className="flex items-center justify-center h-64">
      <p className="text-body-md text-[#bac9c9]">Cargando datos...</p>
    </div>
  )
}

function ErrorState() {
  return (
    <Banner variant="warning" title="Error al cargar datos">
      No se pudo conectar con el backend. Verificá que esté corriendo en localhost:8000.
    </Banner>
  )
}

export default function ResumenEjecutivo() {
  const { data: kpis, isLoading: kpisLoading, error: kpisError } = useKpis()
  const { data: tendencia, isLoading: tendLoading, error: tendError } = useTendenciaGlobal()
  const { data: ranking, isLoading: rankLoading } = useInstitucionesRanking(200)
  const yearStart = useFilters((s) => s.yearStart)
  const yearEnd = useFilters((s) => s.yearEnd)

  const isLoading = kpisLoading || tendLoading
  const hasError = kpisError || tendError

  if (isLoading) return <LoadingState />
  if (hasError) return <ErrorState />

  const includePreData = yearStart < 2014

  // KPI items
  const kpiItems = [
    {
      label: 'Total estudiantes',
      value: kpis ? kpis.total_estudiantes.toLocaleString('es-CO') : '—',
    },
    {
      label: 'Promedio global',
      value: kpis?.promedio_global != null ? kpis.promedio_global.toFixed(1) : 'N/D',
      delta: kpis?.promedio_global != null ? '(2014–presente)' : undefined,
      deltaColor: 'neutral' as const,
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

  // Line chart data
  const tendencia2014 = (tendencia ?? []).filter((d) => d.anio >= 2014)
  const lineData = tendencia2014.length > 0 ? tendencia2014 : (tendencia ?? [])
  const promNacional =
    lineData.length > 0 ? lineData.reduce((s, d) => s + d.promedio, 0) / lineData.length : 0

  const chartData = [
    {
      type: 'scatter' as const,
      mode: 'lines+markers' as const,
      name: 'Promedio nacional',
      x: lineData.map((d) => d.anio),
      y: lineData.map((d) => d.promedio),
      line: { color: '#55eff4', width: 2 },
      marker: { color: '#55eff4', size: 6 },
    },
  ]

  const chartLayout = {
    height: 320,
    shapes: [
      {
        type: 'rect' as const,
        x0: 2019.5,
        x1: 2020.5,
        y0: 0,
        y1: 1,
        yref: 'paper' as const,
        fillcolor: '#ffb4ab',
        opacity: 0.08,
        line: { width: 0 },
      },
    ],
    annotations: [
      {
        x: 2020,
        y: 1,
        yref: 'paper' as const,
        text: 'COVID',
        showarrow: false,
        font: { color: '#ffb4ab', size: 10, family: 'Geist Mono' },
        yanchor: 'top' as const,
      },
    ],
    xaxis: { title: { text: 'Año' }, dtick: 1 },
    yaxis: { title: { text: 'Promedio' } },
  }

  // Bar chart: estudiantes por año (HU-25)
  const estudiantesPorAnio = (tendencia ?? []).filter((d) => d.anio >= 2014)
  const barData = [
    {
      type: 'bar' as const,
      name: 'Estudiantes evaluados',
      x: estudiantesPorAnio.map((d) => d.anio),
      y: estudiantesPorAnio.map((d) => d.n_estudiantes ?? 0),
      marker: { color: '#55eff4' },
    },
  ]

  // Institutions below national average
  const promGlobal = kpis?.promedio_global ?? 0
  const threshold = promGlobal * 0.97
  const instBajoPromedio = !rankLoading && ranking
    ? ranking
        .filter((r) => r.promedio < threshold)
        .sort((a, b) => a.promedio - b.promedio)
        .slice(0, 10)
        .map((r) => ({ ...r } as Record<string, unknown>))
    : []

  const instColumns = [
    { key: 'nombre', label: 'Institución' },
    {
      key: 'promedio',
      label: 'Promedio',
      render: (v: unknown) => (typeof v === 'number' ? v.toFixed(1) : String(v)),
    },
    { key: 'tipo_colegio', label: 'Tipo' },
    { key: 'municipio', label: 'Municipio' },
  ]

  // Auto text
  const topAnio = lineData.reduce(
    (best, d) => (d.promedio > best.promedio ? d : best),
    lineData[0] ?? { anio: 0, promedio: 0 }
  )
  const latestAnio = lineData.at(-1)

  return (
    <div>
      <h1 className="text-headline-lg font-sans text-[#55eff4] mb-2">Resumen ejecutivo</h1>
      <p className="text-body-md text-[#bac9c9] mb-6">
        Análisis histórico {yearStart} – {yearEnd} · Resultados ICFES Saber 11
      </p>

      {includePreData && (
        <Banner variant="warning" title="Datos pre-2014 incluidos">
          Los años 2010–2013 no registran puntaje global (formato ICFES anterior). El análisis de
          promedios refleja únicamente datos desde 2014.
        </Banner>
      )}

      <KpiGrid items={kpiItems} />

      {/* Main charts grid */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6 mb-8">
        <div className="lg:col-span-2 border border-[#3c494a] bg-[#1a2121] p-6">
          <p className="text-label-caps text-[#bac9c9] uppercase tracking-[0.05em] mb-4">
            Tendencia del promedio nacional
          </p>
          <PlotlyChart data={chartData} layout={chartLayout} />
        </div>

        <div className="border border-[#3c494a] bg-[#1a2121] p-6">
          <p className="text-label-caps text-[#bac9c9] uppercase tracking-[0.05em] mb-4">
            Distribución por área
          </p>
          {tendencia2014.length > 0 ? (
            <PlotlyChart
              data={[
                {
                  type: 'scatter' as const,
                  mode: 'lines' as const,
                  name: 'Global',
                  x: tendencia2014.map((d) => d.anio),
                  y: tendencia2014.map((d) => d.promedio),
                  fill: 'tozeroy' as const,
                  fillcolor: 'rgba(85,239,244,0.08)',
                  line: { color: '#55eff4', width: 2 },
                },
              ]}
              layout={{
                height: 280,
                xaxis: { dtick: 2 },
                yaxis: { title: { text: 'Promedio' } },
              }}
            />
          ) : (
            <p className="text-body-md text-[#bac9c9]">Sin datos disponibles.</p>
          )}
        </div>
      </div>

      {/* Bar chart */}
      <div className="border border-[#3c494a] bg-[#1a2121] p-6 mb-8">
        <p className="text-label-caps text-[#bac9c9] uppercase tracking-[0.05em] mb-4">
          Estudiantes evaluados por año (2014–presente)
        </p>
        <PlotlyChart
          data={barData}
          layout={{
            height: 260,
            barmode: 'group',
            xaxis: { dtick: 1 },
            yaxis: { title: { text: 'Estudiantes' } },
          }}
        />
      </div>

      {/* Hallazgos */}
      <SectionHeader title="Hallazgos principales" />
      <div className="border border-[#3c494a] bg-[#1a2121] p-6 mb-8 space-y-3">
        {topAnio.anio > 0 && (
          <p className="text-body-md text-[#bac9c9]">
            El promedio más alto registrado fue{' '}
            <span className="font-mono text-[#55eff4]">{topAnio.promedio.toFixed(1)}</span> en{' '}
            <span className="font-mono text-[#55eff4]">{topAnio.anio}</span>.
          </p>
        )}
        {latestAnio && (
          <p className="text-body-md text-[#bac9c9]">
            En <span className="font-mono text-[#55eff4]">{latestAnio.anio}</span> el promedio fue{' '}
            <span className="font-mono text-[#55eff4]">{latestAnio.promedio.toFixed(1)}</span>,
            comparado con el promedio histórico de{' '}
            <span className="font-mono text-[#55eff4]">{promNacional.toFixed(1)}</span>.
          </p>
        )}
        {kpis && (
          <p className="text-body-md text-[#bac9c9]">
            Se analizaron{' '}
            <span className="font-mono text-[#55eff4]">
              {kpis.total_estudiantes.toLocaleString('es-CO')}
            </span>{' '}
            registros de{' '}
            <span className="font-mono text-[#55eff4]">
              {kpis.total_instituciones.toLocaleString('es-CO')}
            </span>{' '}
            instituciones.
          </p>
        )}
      </div>

      {/* Institutions below average */}
      {kpis?.promedio_global != null && (
        <>
          <SectionHeader
            title="Instituciones bajo el promedio nacional"
            subtitle={`Instituciones con promedio inferior al ${((1 - 0.97) * 100).toFixed(0)}% del promedio nacional (${promGlobal.toFixed(1)})`}
          />
          <DataTable
            columns={instColumns}
            rows={instBajoPromedio}
            emptyMessage="No se encontraron instituciones bajo el umbral."
          />
        </>
      )}
    </div>
  )
}
