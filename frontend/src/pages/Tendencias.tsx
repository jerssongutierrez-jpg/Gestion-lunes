import { useState } from 'react'
import { useTendenciaGlobal, useTendenciaIngles, useTendenciaPorArea } from '../hooks/useApi'
import { useFilters } from '../hooks/useFilters'
import SectionHeader from '../components/ui/SectionHeader'
import Banner from '../components/ui/Banner'
import PlotlyChart from '../components/charts/PlotlyChart'

const AREA_COLORS: Record<string, string> = {
  'Matemáticas': '#55eff4',
  'Lectura Crítica': '#4edea3',
  'Inglés': '#ffd1a5',
  'Sociales': '#ffb4ab',
  'Ciencias': '#27d2d7',
}

export default function Tendencias() {
  const { data: global, isLoading: gLoading, error: gError } = useTendenciaGlobal()
  const { data: ingles, isLoading: iLoading, error: iError } = useTendenciaIngles()
  const { data: porArea } = useTendenciaPorArea()
  const yearStart = useFilters((s) => s.yearStart)

  const globalFilt = (global ?? []).filter((d) => d.anio >= 2014)
  const availableYears = globalFilt.map((d) => d.anio).sort((a, b) => a - b)

  const [yearA, setYearA] = useState<number>(availableYears[0] ?? 2014)
  const [yearB, setYearB] = useState<number>(availableYears.at(-1) ?? 2022)

  if (gLoading || iLoading) {
    return (
      <div className="flex items-center justify-center h-64">
        <p className="text-body-md text-[#bac9c9]">Cargando datos...</p>
      </div>
    )
  }

  if (gError || iError) {
    return (
      <Banner variant="warning" title="Error al cargar datos">
        No se pudo conectar con el backend. Verificá que esté corriendo en localhost:8000.
      </Banner>
    )
  }

  const inglesFilt = (ingles ?? []).filter((d) => d.anio >= 2014)
  const areas = [...new Set((porArea ?? []).map((d) => d.area))].filter((a) => a !== 'Global')

  const dataA = globalFilt.find((d) => d.anio === yearA)
  const dataB = globalFilt.find((d) => d.anio === yearB)
  const deltaNum = dataA && dataB ? dataB.promedio - dataA.promedio : null

  return (
    <div>
      <h1 className="text-headline-lg font-sans text-[#55eff4] mb-2">Tendencias históricas</h1>
      <p className="text-body-md text-[#bac9c9] mb-6">
        Evolución del rendimiento académico desde 2014.
      </p>

      {yearStart < 2014 && (
        <Banner variant="warning" title="Datos pre-2014 excluidos">
          Las gráficas muestran únicamente datos desde 2014 donde el puntaje global es válido.
        </Banner>
      )}

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6 mb-8">
        <div className="border border-[#3c494a] bg-[#1a2121] p-6">
          <p className="text-label-caps text-[#bac9c9] uppercase tracking-[0.05em] mb-4">
            Promedio global por año
          </p>
          <PlotlyChart
            data={[
              {
                type: 'scatter',
                mode: 'lines+markers',
                name: 'Global',
                x: globalFilt.map((d) => d.anio),
                y: globalFilt.map((d) => d.promedio),
                line: { color: '#55eff4', width: 2 },
                marker: { color: '#55eff4', size: 6 },
              },
            ]}
            layout={{
              height: 300,
              xaxis: { title: { text: 'Año' }, dtick: 1 },
              yaxis: { title: { text: 'Promedio' } },
              shapes: [
                {
                  type: 'rect',
                  x0: 2019.5,
                  x1: 2020.5,
                  y0: 0,
                  y1: 1,
                  yref: 'paper',
                  fillcolor: '#ffb4ab',
                  opacity: 0.08,
                  line: { width: 0 },
                },
              ],
              annotations: [
                {
                  x: 2020,
                  y: 1,
                  yref: 'paper',
                  text: 'COVID',
                  showarrow: false,
                  font: { color: '#ffb4ab', size: 10, family: 'Geist Mono' },
                  yanchor: 'top',
                },
              ],
            }}
          />
        </div>

        <div className="border border-[#3c494a] bg-[#1a2121] p-6">
          <p className="text-label-caps text-[#bac9c9] uppercase tracking-[0.05em] mb-4">
            Promedio inglés por año
          </p>
          <PlotlyChart
            data={[
              {
                type: 'scatter',
                mode: 'lines+markers',
                name: 'Inglés',
                x: inglesFilt.map((d) => d.anio),
                y: inglesFilt.map((d) => d.promedio),
                line: { color: '#ffd1a5', width: 2 },
                marker: { color: '#ffd1a5', size: 6 },
              },
            ]}
            layout={{
              height: 300,
              xaxis: { title: { text: 'Año' }, dtick: 1 },
              yaxis: { title: { text: 'Promedio' } },
            }}
          />
        </div>
      </div>

      {areas.length > 0 && (
        <>
          <SectionHeader
            title="Tendencia por área"
            subtitle="Evolución histórica de cada materia evaluada"
          />
          <div className="grid grid-cols-2 lg:grid-cols-5 gap-4 mb-8">
            {areas.slice(0, 5).map((area) => {
              const areaData = (porArea ?? [])
                .filter((d) => d.area === area && d.anio >= 2014)
                .sort((a, b) => a.anio - b.anio)
              const color = AREA_COLORS[area] ?? '#55eff4'
              return (
                <div key={area} className="border border-[#3c494a] bg-[#1a2121] p-4">
                  <p className="text-label-caps text-[#bac9c9] uppercase tracking-[0.05em] mb-2 truncate text-[9px]">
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
                      xaxis: { showticklabels: true, dtick: 3, tickfont: { size: 9 } },
                      yaxis: { showticklabels: true, tickfont: { size: 9 } },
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

      <SectionHeader
        title="Comparar dos períodos"
        subtitle="Seleccioná dos años para comparar el promedio nacional"
      />
      <div className="border border-[#3c494a] bg-[#1a2121] p-6 mb-8">
        <div className="grid grid-cols-1 md:grid-cols-2 gap-6 mb-6">
          {[
            { label: 'Año A', value: yearA, onChange: setYearA },
            { label: 'Año B', value: yearB, onChange: setYearB },
          ].map(({ label, value, onChange }) => (
            <div key={label}>
              <label className="block text-label-caps text-[#bac9c9] uppercase tracking-[0.05em] mb-2">
                {label}
              </label>
              <select
                value={value}
                onChange={(e) => onChange(Number(e.target.value))}
                className="w-full bg-[#242b2b] border border-[#3c494a] text-[#dde4e3] font-mono text-sm px-3 py-2 focus:outline-none focus:border-[#55eff4] transition-colors duration-150"
              >
                {availableYears.map((y) => (
                  <option key={y} value={y}>
                    {y}
                  </option>
                ))}
              </select>
            </div>
          ))}
        </div>

        <div className="grid grid-cols-3 divide-x divide-[#3c494a] border border-[#3c494a]">
          <div className="p-6">
            <p className="text-label-caps text-[#bac9c9] uppercase tracking-[0.05em] mb-2">
              Promedio {yearA}
            </p>
            <p className="text-data-lg font-mono text-[#55eff4]">
              {dataA ? dataA.promedio.toFixed(1) : '—'}
            </p>
          </div>
          <div className="p-6">
            <p className="text-label-caps text-[#bac9c9] uppercase tracking-[0.05em] mb-2">
              Promedio {yearB}
            </p>
            <p className="text-data-lg font-mono text-[#55eff4]">
              {dataB ? dataB.promedio.toFixed(1) : '—'}
            </p>
          </div>
          <div className="p-6">
            <p className="text-label-caps text-[#bac9c9] uppercase tracking-[0.05em] mb-2">
              Delta
            </p>
            <p
              className={`text-data-lg font-mono ${
                deltaNum == null
                  ? 'text-[#bac9c9]'
                  : deltaNum > 0
                  ? 'text-[#4edea3]'
                  : deltaNum < 0
                  ? 'text-[#ffb4ab]'
                  : 'text-[#bac9c9]'
              }`}
            >
              {deltaNum != null
                ? (deltaNum > 0 ? '+' : '') + deltaNum.toFixed(1)
                : '—'}
            </p>
          </div>
        </div>
      </div>
    </div>
  )
}
