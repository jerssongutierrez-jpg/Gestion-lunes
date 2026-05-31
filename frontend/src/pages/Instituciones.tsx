import { useState, useMemo } from 'react'
import {
  useInstitucionesRanking,
  useInstitucionesComparar,
  useInstitucionesMejora,
  useTendenciaGlobal,
} from '../hooks/useApi'
import SectionHeader from '../components/ui/SectionHeader'
import Banner from '../components/ui/Banner'
import DataTable from '../components/ui/DataTable'
import Badge from '../components/ui/Badge'
import PlotlyChart from '../components/charts/PlotlyChart'
import type { InstitucionRanking } from '../lib/types'

type NivelDesempeno = 'A' | 'A-' | 'B' | 'C'

function tipoToNivel(tipo: string): NivelDesempeno {
  const t = tipo.toLowerCase()
  if (t.includes('oficial') || t.includes('público') || t.includes('publico')) return 'B'
  if (t.includes('privado') || t.includes('no oficial')) return 'A-'
  return 'C'
}

const globalFilt = (data: { anio: number; promedio: number }[]) =>
  data.filter((d) => d.anio >= 2014)

export default function Instituciones() {
  const [topN, setTopN] = useState(20)
  const [searchQuery, setSearchQuery] = useState('')
  const [selectedInst, setSelectedInst] = useState<string | null>(null)
  const [yearFrom, setYearFrom] = useState(2015)
  const [yearTo, setYearTo] = useState(2022)

  const { data: ranking, isLoading: rankLoading, error: rankError } = useInstitucionesRanking(500)
  const { data: comparar, isLoading: compLoading } = useInstitucionesComparar(selectedInst)
  const { data: mejora, isLoading: mejoraLoading } = useInstitucionesMejora(yearFrom, yearTo)
  const { data: tendGlobal } = useTendenciaGlobal()

  const topInst = useMemo(() => (ranking ?? []).slice(0, topN), [ranking, topN])

  const searchResults = useMemo(() => {
    if (!searchQuery.trim()) return []
    const q = searchQuery.toLowerCase()
    return (ranking ?? [])
      .filter((r) => r.nombre.toLowerCase().includes(q))
      .slice(0, 20)
  }, [ranking, searchQuery])

  // Group by tipo for bar chart
  const tipoData = useMemo(() => {
    const map: Record<string, { publico: number[]; privado: number[] }> = {}
    ;(ranking ?? []).forEach((r) => {
      const tipo = r.tipo_colegio?.toLowerCase() ?? ''
      const isPublico = tipo.includes('oficial') || tipo.includes('público') || tipo.includes('publico')
      const key = isPublico ? 'Público' : 'Privado'
      if (!map[key]) map[key] = { publico: [], privado: [] }
    })
    const publicos = (ranking ?? []).filter((r) => {
      const t = r.tipo_colegio?.toLowerCase() ?? ''
      return t.includes('oficial') || t.includes('público') || t.includes('publico')
    })
    const privados = (ranking ?? []).filter((r) => {
      const t = r.tipo_colegio?.toLowerCase() ?? ''
      return !t.includes('oficial') && !t.includes('público') && !t.includes('publico')
    })
    const promPublico = publicos.length
      ? publicos.reduce((s, r) => s + r.promedio, 0) / publicos.length
      : 0
    const promPrivado = privados.length
      ? privados.reduce((s, r) => s + r.promedio, 0) / privados.length
      : 0
    return { promPublico, promPrivado, nPublico: publicos.length, nPrivado: privados.length }
  }, [ranking])

  const availableYears = globalFilt(tendGlobal ?? []).map((d) => d.anio).sort((a, b) => a - b)

  if (rankLoading) {
    return (
      <div className="flex items-center justify-center h-64">
        <p className="text-body-md text-[#bac9c9]">Cargando instituciones...</p>
      </div>
    )
  }

  if (rankError) {
    return (
      <Banner variant="warning" title="Error al cargar datos">
        No se pudo conectar con el backend.
      </Banner>
    )
  }

  const rankingColumns = [
    {
      key: '_rank',
      label: '#',
      render: (_v: unknown, row: Record<string, unknown>) => {
        const idx = (ranking ?? []).findIndex((r) => r.nombre === row.nombre)
        return <span className="text-[#bac9c9]">{idx + 1}</span>
      },
    },
    { key: 'nombre', label: 'Institución' },
    {
      key: 'promedio',
      label: 'Promedio',
      render: (v: unknown) =>
        typeof v === 'number' ? (
          <span className="text-[#55eff4]">{v.toFixed(1)}</span>
        ) : String(v),
    },
    {
      key: 'tipo_colegio',
      label: 'Tipo',
      render: (v: unknown) => <Badge nivel={tipoToNivel(String(v ?? ''))} />,
    },
    { key: 'municipio', label: 'Municipio' },
  ]

  const mejoraColumns = [
    { key: 'nombre', label: 'Institución' },
    {
      key: 'delta',
      label: `Delta ${yearFrom}→${yearTo}`,
      render: (v: unknown) => {
        const n = typeof v === 'number' ? v : parseFloat(String(v))
        return (
          <span className={n >= 0 ? 'text-[#4edea3]' : 'text-[#ffb4ab]'}>
            {n >= 0 ? '+' : ''}
            {n.toFixed(1)}
          </span>
        )
      },
    },
  ]

  return (
    <div>
      <h1 className="text-headline-lg font-sans text-[#55eff4] mb-2">Análisis institucional</h1>
      <p className="text-body-md text-[#bac9c9] mb-6">
        Comparativa entre instituciones educativas de Colombia.
      </p>

      {/* Overview charts */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6 mb-8">
        <div className="lg:col-span-2 border border-[#3c494a] bg-[#1a2121] p-6">
          <p className="text-label-caps text-[#bac9c9] uppercase tracking-[0.05em] mb-4">
            Comparativa pública vs privada
          </p>
          <PlotlyChart
            data={[
              {
                type: 'bar',
                name: 'Promedio',
                x: ['Instituciones públicas', 'Instituciones privadas'],
                y: [tipoData.promPublico, tipoData.promPrivado],
                marker: { color: ['#55eff4', '#4edea3'] },
                text: [tipoData.promPublico.toFixed(1), tipoData.promPrivado.toFixed(1)],
                textposition: 'outside',
              },
            ]}
            layout={{
              height: 300,
              yaxis: { title: { text: 'Promedio global' } },
              showlegend: false,
            }}
          />
        </div>

        <div className="border border-[#3c494a] bg-[#1a2121] p-6">
          <p className="text-label-caps text-[#bac9c9] uppercase tracking-[0.05em] mb-4">
            Distribución de puntajes
          </p>
          <PlotlyChart
            data={[
              {
                type: 'scatter',
                mode: 'markers',
                name: 'Institución',
                x: (ranking ?? []).slice(0, 200).map((r) => r.promedio),
                y: (ranking ?? []).slice(0, 200).map((_, i) => i + 1),
                marker: {
                  color: (ranking ?? []).slice(0, 200).map((r) => r.promedio),
                  colorscale: 'RdYlGn',
                  size: 6,
                  showscale: false,
                },
                text: (ranking ?? []).slice(0, 200).map((r) => r.nombre),
                hovertemplate: '<b>%{text}</b><br>Promedio: %{x:.1f}<extra></extra>',
              },
            ]}
            layout={{
              height: 300,
              xaxis: { title: { text: 'Promedio' } },
              yaxis: { title: { text: 'Rank' }, autorange: 'reversed' },
              showlegend: false,
            }}
          />
        </div>
      </div>

      {/* Ranking */}
      <SectionHeader title="Ranking de instituciones" subtitle="Top N por promedio del puntaje global" />
      <div className="mb-4 flex items-center gap-4">
        <label className="text-label-caps text-[#bac9c9] uppercase tracking-[0.05em]">
          Mostrar top
        </label>
        <input
          type="range"
          min={5}
          max={50}
          step={5}
          value={topN}
          onChange={(e) => setTopN(Number(e.target.value))}
          className="w-40 accent-[#55eff4]"
        />
        <span className="text-data-sm font-mono text-[#55eff4]">{topN}</span>
      </div>
      <div className="mb-8">
        <DataTable
          columns={rankingColumns}
          rows={topInst as unknown as Record<string, unknown>[]}
          emptyMessage="Sin datos de ranking."
        />
      </div>

      {/* Institution vs national */}
      <SectionHeader
        title="Institución vs promedio nacional"
        subtitle="Comparar la evolución de una institución con el promedio nacional"
      />
      <div className="border border-[#3c494a] bg-[#1a2121] p-6 mb-8">
        <div className="mb-4">
          <label className="block text-label-caps text-[#bac9c9] uppercase tracking-[0.05em] mb-2">
            Buscar institución
          </label>
          <input
            type="text"
            value={searchQuery}
            onChange={(e) => {
              setSearchQuery(e.target.value)
              setSelectedInst(null)
            }}
            placeholder="Nombre de la institución..."
            className="w-full bg-[#242b2b] border border-[#3c494a] text-[#dde4e3] font-mono text-sm px-3 py-2 focus:outline-none focus:border-[#55eff4] transition-colors duration-150 placeholder:text-[#3c494a]"
          />
        </div>

        {searchResults.length > 0 && !selectedInst && (
          <div className="mb-4">
            <label className="block text-label-caps text-[#bac9c9] uppercase tracking-[0.05em] mb-2">
              Resultados ({searchResults.length})
            </label>
            <select
              size={Math.min(searchResults.length, 6)}
              onChange={(e) => setSelectedInst(e.target.value)}
              className="w-full bg-[#242b2b] border border-[#3c494a] text-[#dde4e3] font-mono text-sm px-3 py-1 focus:outline-none focus:border-[#55eff4]"
            >
              {searchResults.map((r: InstitucionRanking) => (
                <option key={r.nombre} value={r.nombre}>
                  {r.nombre} — {r.municipio}
                </option>
              ))}
            </select>
          </div>
        )}

        {selectedInst && (
          <div className="mb-4 flex items-center gap-3">
            <span className="text-body-md text-[#dde4e3] font-mono">{selectedInst}</span>
            <button
              onClick={() => { setSelectedInst(null); setSearchQuery('') }}
              className="text-label-caps text-[#ffb4ab] uppercase tracking-[0.05em] hover:text-[#dde4e3] transition-colors duration-150"
            >
              Limpiar
            </button>
          </div>
        )}

        {compLoading && selectedInst && (
          <p className="text-body-md text-[#bac9c9]">Cargando comparación...</p>
        )}

        {comparar && selectedInst && (
          <PlotlyChart
            data={[
              {
                type: 'scatter',
                mode: 'lines+markers',
                name: selectedInst,
                x: comparar.institucion.map((d) => d.anio),
                y: comparar.institucion.map((d) => d.promedio),
                line: { color: '#55eff4', width: 2 },
                marker: { color: '#55eff4', size: 6 },
              },
              {
                type: 'scatter',
                mode: 'lines',
                name: 'Promedio nacional',
                x: comparar.nacional.map((d) => d.anio),
                y: comparar.nacional.map((d) => d.promedio),
                line: { color: '#4edea3', width: 2, dash: 'dash' },
              },
            ]}
            layout={{
              height: 300,
              xaxis: { title: { text: 'Año' }, dtick: 1 },
              yaxis: { title: { text: 'Promedio' } },
            }}
          />
        )}

        {!selectedInst && searchResults.length === 0 && (
          <p className="text-body-md text-[#bac9c9]">
            Escribí el nombre de una institución para comparar.
          </p>
        )}
      </div>

      {/* Mejora entre años */}
      <SectionHeader
        title="Mayor mejora entre dos años"
        subtitle="Instituciones con mayor delta positivo entre los años seleccionados"
      />
      <div className="border border-[#3c494a] bg-[#1a2121] p-6 mb-8">
        <div className="grid grid-cols-2 gap-4 mb-6">
          {[
            { label: 'Desde', value: yearFrom, set: setYearFrom },
            { label: 'Hasta', value: yearTo, set: setYearTo },
          ].map(({ label, value, set }) => (
            <div key={label}>
              <label className="block text-label-caps text-[#bac9c9] uppercase tracking-[0.05em] mb-2">
                {label}
              </label>
              <select
                value={value}
                onChange={(e) => set(Number(e.target.value))}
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

        {mejoraLoading ? (
          <p className="text-body-md text-[#bac9c9]">Calculando...</p>
        ) : (
          <DataTable
            columns={mejoraColumns}
            rows={(mejora ?? []).slice(0, 20) as unknown as Record<string, unknown>[]}
            emptyMessage="Sin datos para el período seleccionado."
          />
        )}
      </div>
    </div>
  )
}
