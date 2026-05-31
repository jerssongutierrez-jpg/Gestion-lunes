import { useGeografia } from '../hooks/useApi'
import { useFilters } from '../hooks/useFilters'
import SectionHeader from '../components/ui/SectionHeader'
import Banner from '../components/ui/Banner'
import PlotlyChart from '../components/charts/PlotlyChart'

export default function Geografia() {
  const { data, isLoading, error } = useGeografia()
  const yearStart = useFilters((s) => s.yearStart)

  if (isLoading) {
    return (
      <div className="flex items-center justify-center h-64">
        <p className="text-body-md text-[#bac9c9]">Cargando datos geográficos...</p>
      </div>
    )
  }

  if (error) {
    return (
      <Banner variant="warning" title="Error al cargar datos">
        No se pudo conectar con el backend. Verificá que esté corriendo en localhost:8000.
      </Banner>
    )
  }

  const sorted = [...(data ?? [])].sort((a, b) => b.promedio - a.promedio)

  // Bar chart horizontal
  const barData = [
    {
      type: 'bar' as const,
      orientation: 'h' as const,
      name: 'Promedio',
      x: sorted.map((d) => d.promedio),
      y: sorted.map((d) => d.departamento),
      marker: {
        color: sorted.map((d) => d.promedio),
        colorscale: 'RdYlGn' as const,
        showscale: true,
        colorbar: { thickness: 12, tickfont: { size: 10, family: 'Geist Mono' } },
      },
      text: sorted.map((d) => d.promedio.toFixed(1)),
      textposition: 'outside' as const,
    },
  ]

  // Treemap
  const treemapData = [
    {
      type: 'treemap' as const,
      labels: (data ?? []).map((d) => d.departamento),
      parents: (data ?? []).map(() => ''),
      values: (data ?? []).map((d) => d.n_estudiantes),
      marker: {
        colors: (data ?? []).map((d) => d.promedio),
        colorscale: 'RdYlGn' as const,
        showscale: false,
      },
      textinfo: 'label+value' as const,
      hovertemplate: '<b>%{label}</b><br>Estudiantes: %{value:,}<br>Promedio: %{color:.1f}<extra></extra>',
    },
  ]

  const totalEstudiantes = (data ?? []).reduce((s, d) => s + d.n_estudiantes, 0)

  return (
    <div>
      <h1 className="text-headline-lg font-sans text-[#55eff4] mb-2">Análisis geográfico</h1>
      <p className="text-body-md text-[#bac9c9] mb-6">
        Distribución del rendimiento por departamento.
        Cobertura:{' '}
        <span className="font-mono text-[#55eff4]">{(data ?? []).length}</span> departamentos ·{' '}
        <span className="font-mono text-[#55eff4]">{totalEstudiantes.toLocaleString('es-CO')}</span>{' '}
        estudiantes.
      </p>

      {yearStart < 2014 && (
        <Banner variant="warning" title="Datos pre-2014 incluidos">
          El puntaje global solo es válido desde 2014. Los promedios geográficos excluyen
          registros pre-2014 automáticamente.
        </Banner>
      )}

      <SectionHeader
        title="Ranking departamental"
        subtitle="Promedio del puntaje global por departamento (solo 2014+)"
      />

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6 mb-8">
        <div className="border border-[#3c494a] bg-[#1a2121] p-6">
          <p className="text-label-caps text-[#bac9c9] uppercase tracking-[0.05em] mb-4">
            Promedio por departamento
          </p>
          <PlotlyChart
            data={barData}
            layout={{
              height: Math.max(400, sorted.length * 22),
              margin: { l: 160, r: 60, t: 20, b: 40 },
              xaxis: { title: { text: 'Promedio global' }, tickfont: { size: 10 } },
              yaxis: { automargin: true, tickfont: { size: 10 } },
            }}
          />
        </div>

        <div className="border border-[#3c494a] bg-[#1a2121] p-6">
          <p className="text-label-caps text-[#bac9c9] uppercase tracking-[0.05em] mb-4">
            Volumen de estudiantes por departamento
          </p>
          <PlotlyChart
            data={treemapData}
            layout={{
              height: Math.max(400, sorted.length * 22),
              margin: { l: 8, r: 8, t: 20, b: 8 },
            }}
          />
        </div>
      </div>

      {/* Stats table */}
      <SectionHeader title="Resumen estadístico" />
      <div className="border border-[#3c494a] overflow-x-auto mb-8">
        <table className="w-full">
          <thead className="bg-[#242b2b]">
            <tr>
              {['#', 'Departamento', 'Promedio', 'Estudiantes'].map((h) => (
                <th
                  key={h}
                  className="px-4 py-3 text-left text-label-caps font-sans uppercase tracking-[0.05em] text-[#bac9c9]"
                >
                  {h}
                </th>
              ))}
            </tr>
          </thead>
          <tbody className="divide-y divide-[#3c494a]">
            {sorted.slice(0, 20).map((d, i) => (
              <tr key={d.departamento} className="hover:bg-[#2f3636] transition-colors duration-150">
                <td className="px-4 py-3 text-data-sm font-mono text-[#bac9c9]">{i + 1}</td>
                <td className="px-4 py-3 text-data-sm font-mono text-[#dde4e3]">{d.departamento}</td>
                <td className="px-4 py-3 text-data-sm font-mono text-[#55eff4]">
                  {d.promedio.toFixed(1)}
                </td>
                <td className="px-4 py-3 text-data-sm font-mono text-[#dde4e3]">
                  {d.n_estudiantes.toLocaleString('es-CO')}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  )
}
