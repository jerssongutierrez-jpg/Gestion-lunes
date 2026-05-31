import { useMemo } from 'react'
import {
  useEquidadGenero,
  useEquidadInternet,
  useEquidadEducacion,
  useTendenciaPorArea,
} from '../hooks/useApi'
import { useFilters } from '../hooks/useFilters'
import SectionHeader from '../components/ui/SectionHeader'
import Banner from '../components/ui/Banner'
import PlotlyChart from '../components/charts/PlotlyChart'
import type { GeneroData } from '../lib/types'

const GENERO_COLORS: Record<string, string> = {
  M: '#55eff4',
  F: '#4edea3',
  Masculino: '#55eff4',
  Femenino: '#4edea3',
}

export default function EquidadFactores() {
  const { data: genero, isLoading: gLoading, error: gError } = useEquidadGenero()
  const { data: internet, isLoading: iLoading } = useEquidadInternet()
  const { data: educacion, isLoading: eLoading } = useEquidadEducacion()
  const { data: porArea } = useTendenciaPorArea()
  const yearStart = useFilters((s) => s.yearStart)

  // Brechas por año (M - F)
  const brechas = useMemo(() => {
    if (!genero) return []
    const anios = [...new Set(genero.map((d) => d.anio))].sort((a, b) => a - b)
    return anios.map((anio) => {
      const rows = genero.filter((d) => d.anio === anio)
      const mRow = rows.find((d) => d.genero === 'M' || d.genero === 'Masculino')
      const fRow = rows.find((d) => d.genero === 'F' || d.genero === 'Femenino')
      const diff = mRow && fRow ? mRow.promedio - fRow.promedio : null
      return { anio, m: mRow?.promedio ?? null, f: fRow?.promedio ?? null, diff }
    })
  }, [genero])

  // Genero groups
  const generos = useMemo(
    () => [...new Set((genero ?? []).map((d) => d.genero))],
    [genero]
  )

  // Lectura Crítica trend from porArea
  const lecturaData = useMemo(
    () =>
      (porArea ?? [])
        .filter((d) => d.area === 'lectura' && d.anio >= 2014)
        .sort((a, b) => a.anio - b.anio),
    [porArea]
  )

  if (gLoading) {
    return (
      <div className="flex items-center justify-center h-64">
        <p className="text-body-md text-[#bac9c9]">Cargando datos de equidad...</p>
      </div>
    )
  }

  if (gError) {
    return (
      <Banner variant="warning" title="Error al cargar datos">
        No se pudo conectar con el backend.
      </Banner>
    )
  }

  const generoFilt = (genero ?? []).filter((d) => d.anio >= 2014)

  // Line data per gender
  const generoLineData = generos.map((g) => {
    const rows = generoFilt
      .filter((d) => d.genero === g)
      .sort((a: GeneroData, b: GeneroData) => a.anio - b.anio)
    return {
      type: 'scatter' as const,
      mode: 'lines+markers' as const,
      name: g === 'M' ? 'Masculino' : g === 'F' ? 'Femenino' : g,
      x: rows.map((d) => d.anio),
      y: rows.map((d) => d.promedio),
      line: { color: GENERO_COLORS[g] ?? '#55eff4', width: 2 },
      marker: { color: GENERO_COLORS[g] ?? '#55eff4', size: 5 },
    }
  })

  // Grouped bar: avg per gender
  const avgByGenero = generos.map((g) => {
    const rows = generoFilt.filter((d) => d.genero === g)
    const avg = rows.length ? rows.reduce((s, d) => s + d.promedio, 0) / rows.length : 0
    return { g, avg }
  })

  // Box plots for internet
  const boxData = (internet ?? []).map((d) => ({
    type: 'box' as const,
    name: d.acceso_internet === true || d.acceso_internet === 'Si' || d.acceso_internet === 'S'
      ? 'Con internet'
      : 'Sin internet',
    q1: [d.q1],
    median: [d.mediana],
    q3: [d.q3],
    lowerfence: [d.whisker_low],
    upperfence: [d.whisker_high],
    mean: [d.media],
    boxmean: true as const,
    marker: {
      color:
        d.acceso_internet === true || d.acceso_internet === 'Si' || d.acceso_internet === 'S'
          ? '#55eff4'
          : '#ffb4ab',
    },
  }))

  return (
    <div>
      <h1 className="text-headline-lg font-sans text-[#55eff4] mb-2">Equidad y factores</h1>
      <p className="text-body-md text-[#bac9c9] mb-6">
        Análisis de brechas por género, acceso a internet y nivel educativo del hogar.
      </p>

      {yearStart < 2014 && (
        <Banner variant="warning" title="Datos pre-2014 incluidos en filtro">
          El análisis de equidad utiliza únicamente registros con puntaje global válido (desde 2014).
        </Banner>
      )}

      {/* Género legend */}
      <div className="flex items-center gap-6 mb-6">
        <div className="flex items-center gap-2">
          <span className="inline-block w-3 h-3 rounded-full bg-[#55eff4]" />
          <span className="text-body-md text-[#bac9c9]">Masculino (M)</span>
        </div>
        <div className="flex items-center gap-2">
          <span className="inline-block w-3 h-3 rounded-full bg-[#4edea3]" />
          <span className="text-body-md text-[#bac9c9]">Femenino (F)</span>
        </div>
      </div>

      {/* Género trend + brechas */}
      <SectionHeader
        title="Evolución del puntaje por género"
        subtitle="Promedio global por año y género (2014+)"
      />
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6 mb-8">
        <div className="lg:col-span-2 border border-[#3c494a] bg-[#1a2121] p-6">
          <PlotlyChart
            data={generoLineData}
            layout={{
              height: 320,
              xaxis: { title: { text: 'Año' }, dtick: 1 },
              yaxis: { title: { text: 'Promedio' } },
            }}
          />
        </div>

        <div className="border border-[#3c494a] bg-[#1a2121] p-6 overflow-x-auto">
          <p className="text-label-caps text-[#bac9c9] uppercase tracking-[0.05em] mb-4">
            Brecha M – F por año
          </p>
          <table className="w-full">
            <thead>
              <tr>
                {['Año', 'M', 'F', 'Δ'].map((h) => (
                  <th
                    key={h}
                    className="pb-2 text-left text-label-caps text-[#bac9c9] uppercase tracking-[0.05em]"
                  >
                    {h}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody className="divide-y divide-[#3c494a]">
              {brechas.map((b) => (
                <tr key={b.anio}>
                  <td className="py-2 text-data-sm font-mono text-[#bac9c9]">{b.anio}</td>
                  <td className="py-2 text-data-sm font-mono text-[#55eff4]">
                    {b.m?.toFixed(1) ?? '—'}
                  </td>
                  <td className="py-2 text-data-sm font-mono text-[#4edea3]">
                    {b.f?.toFixed(1) ?? '—'}
                  </td>
                  <td
                    className={`py-2 text-data-sm font-mono ${
                      b.diff == null
                        ? 'text-[#bac9c9]'
                        : b.diff > 0
                        ? 'text-[#55eff4]'
                        : 'text-[#4edea3]'
                    }`}
                  >
                    {b.diff != null ? (b.diff >= 0 ? '+' : '') + b.diff.toFixed(1) : '—'}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      {/* Grouped bar by género */}
      <div className="border border-[#3c494a] bg-[#1a2121] p-6 mb-8">
        <p className="text-label-caps text-[#bac9c9] uppercase tracking-[0.05em] mb-4">
          Promedio promediado por género (todas las áreas)
        </p>
        <PlotlyChart
          data={[
            {
              type: 'bar',
              x: avgByGenero.map((d) => (d.g === 'M' ? 'Masculino' : d.g === 'F' ? 'Femenino' : d.g)),
              y: avgByGenero.map((d) => d.avg),
              marker: {
                color: avgByGenero.map((d) => GENERO_COLORS[d.g] ?? '#55eff4'),
              },
              text: avgByGenero.map((d) => d.avg.toFixed(1)),
              textposition: 'outside',
            },
          ]}
          layout={{
            height: 280,
            yaxis: { title: { text: 'Promedio global' } },
            showlegend: false,
          }}
        />
      </div>

      {/* Internet + Educación */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6 mb-8">
        <div className="border border-[#3c494a] bg-[#1a2121] p-6">
          <p className="text-label-caps text-[#bac9c9] uppercase tracking-[0.05em] mb-4">
            Puntaje global por acceso a internet
          </p>
          {iLoading ? (
            <p className="text-body-md text-[#bac9c9]">Cargando...</p>
          ) : boxData.length > 0 ? (
            <PlotlyChart
              data={boxData}
              layout={{
                height: 300,
                yaxis: { title: { text: 'Puntaje global' } },
                showlegend: false,
              }}
            />
          ) : (
            <p className="text-body-md text-[#bac9c9]">Sin datos disponibles.</p>
          )}
        </div>

        <div className="border border-[#3c494a] bg-[#1a2121] p-6">
          <p className="text-label-caps text-[#bac9c9] uppercase tracking-[0.05em] mb-4">
            Puntaje por nivel educativo del padre
          </p>
          {eLoading ? (
            <p className="text-body-md text-[#bac9c9]">Cargando...</p>
          ) : (educacion ?? []).length > 0 ? (
            <PlotlyChart
              data={[
                {
                  type: 'bar',
                  orientation: 'h',
                  x: (educacion ?? []).map((d) => d.promedio),
                  y: (educacion ?? []).map((d) => d.nivel),
                  marker: {
                    color: (educacion ?? []).map((d) => d.promedio),
                    colorscale: 'RdYlGn',
                    showscale: false,
                  },
                  text: (educacion ?? []).map((d) => d.promedio.toFixed(1)),
                  textposition: 'outside',
                },
              ]}
              layout={{
                height: 300,
                margin: { l: 180, r: 60, t: 20, b: 40 },
                xaxis: { title: { text: 'Promedio' } },
                yaxis: { automargin: true, tickfont: { size: 10 } },
              }}
            />
          ) : (
            <p className="text-body-md text-[#bac9c9]">Sin datos disponibles.</p>
          )}
        </div>
      </div>

      {/* Lectura Crítica */}
      <SectionHeader
        title="Lectura Crítica — tendencia histórica"
        subtitle="Evolución de esta competencia en el período analizado"
      />
      <div className="border border-[#3c494a] bg-[#1a2121] p-6 mb-8">
        {lecturaData.length > 0 ? (
          <>
            <PlotlyChart
              data={[
                {
                  type: 'scatter',
                  mode: 'lines+markers',
                  name: 'Lectura crítica',
                  x: lecturaData.map((d) => d.anio),
                  y: lecturaData.map((d) => d.promedio),
                  line: { color: '#4edea3', width: 2 },
                  marker: { color: '#4edea3', size: 6 },
                },
              ]}
              layout={{
                height: 280,
                xaxis: { title: { text: 'Año' }, dtick: 1 },
                yaxis: { title: { text: 'Promedio' } },
                showlegend: false,
              }}
            />
            <p className="text-[10px] text-[#bac9c9] mt-2">
              Nota: datos de Lectura Crítica desagregados por género no disponibles en este endpoint.
              Usá el filtro de género del sidebar para explorar subconjuntos.
            </p>
          </>
        ) : (
          <p className="text-body-md text-[#bac9c9]">Sin datos de Lectura Crítica disponibles.</p>
        )}
      </div>
    </div>
  )
}
