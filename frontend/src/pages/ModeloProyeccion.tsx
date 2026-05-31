import { useState, useMemo } from 'react'
import { useMutation } from '@tanstack/react-query'
import {
  useModeloProyeccion,
  useInstitucionesRanking,
  useInstitucionesComparar,
} from '../hooks/useApi'
import { useFilters } from '../hooks/useFilters'
import SectionHeader from '../components/ui/SectionHeader'
import Banner from '../components/ui/Banner'
import PlotlyChart from '../components/charts/PlotlyChart'
import type { RFResponse } from '../lib/types'
import api from '../lib/api'

function MetricBox({ label, value }: { label: string; value: string }) {
  return (
    <div className="border-b border-[#3c494a] pb-4 last:border-b-0 last:pb-0">
      <p className="text-label-caps text-[#bac9c9] uppercase tracking-[0.05em] mb-1">{label}</p>
      <p className="text-data-lg font-mono text-[#55eff4]">{value}</p>
    </div>
  )
}

function toSearchParams(params: Record<string, string | string[] | number>) {
  const sp = new URLSearchParams()
  Object.entries(params).forEach(([k, v]) => {
    if (Array.isArray(v)) v.forEach((item) => sp.append(k, item))
    else sp.append(k, String(v))
  })
  return sp.toString()
}

export default function ModeloProyeccion() {
  const [modelType, setModelType] = useState<'Lineal' | 'Ridge'>('Lineal')
  const [showLearningCurve, setShowLearningCurve] = useState(false)
  const [instSearch, setInstSearch] = useState('')
  const [instSelected, setInstSelected] = useState<string | null>(null)

  const { data: modelo, isLoading: mLoading, error: mError } = useModeloProyeccion()
  const { data: ranking } = useInstitucionesRanking(500)
  const { data: instComparar } = useInstitucionesComparar(instSelected)

  const rfMutation = useMutation<RFResponse>({
    mutationFn: () => {
      const params = useFilters.getState().toQueryParams()
      return api.post(`/modelo/random-forest?${toSearchParams(params)}`).then((r) => r.data)
    },
  })

  const instResults = useMemo(() => {
    if (!instSearch.trim()) return []
    const q = instSearch.toLowerCase()
    return (ranking ?? []).filter((r) => r.nombre.toLowerCase().includes(q)).slice(0, 20)
  }, [ranking, instSearch])

  if (mLoading) {
    return (
      <div className="flex items-center justify-center h-64">
        <p className="text-body-md text-[#bac9c9]">Cargando modelo y proyecciones...</p>
      </div>
    )
  }

  if (mError) {
    return (
      <Banner variant="warning" title="Error al cargar modelo">
        No se pudo conectar con el backend.
      </Banner>
    )
  }

  // Chart data
  const historico = modelo?.historico ?? []
  const ajuste = modelo?.ajuste ?? []
  const proyeccion = modelo?.proyeccion ?? []

  const chartData = [
    // Lower bound (invisible, filled below)
    {
      type: 'scatter' as const,
      mode: 'lines' as const,
      name: 'IC inferior',
      x: proyeccion.map((p) => p.anio),
      y: proyeccion.map((p) => p.band_low),
      line: { width: 0 },
      showlegend: false,
    },
    // Upper bound with fill between
    {
      type: 'scatter' as const,
      mode: 'lines' as const,
      name: 'Banda de confianza',
      x: proyeccion.map((p) => p.anio),
      y: proyeccion.map((p) => p.band_high),
      fill: 'tonexty' as const,
      fillcolor: 'rgba(85,239,244,0.08)',
      line: { width: 0 },
      showlegend: true,
    },
    // Historical line
    {
      type: 'scatter' as const,
      mode: 'lines+markers' as const,
      name: 'Histórico',
      x: historico.map((d) => d.anio),
      y: historico.map((d) => d.promedio),
      line: { color: '#55eff4', width: 2 },
      marker: { color: '#55eff4', size: 6 },
    },
    // Model fit
    {
      type: 'scatter' as const,
      mode: 'lines' as const,
      name: `Ajuste ${modelType}`,
      x: ajuste.map((a) => a.anio),
      y: ajuste.map((a) => a.ajuste),
      line: { color: '#4edea3', width: 2, dash: 'dot' as const },
    },
    // Projection
    {
      type: 'scatter' as const,
      mode: 'lines+markers' as const,
      name: 'Proyección',
      x: proyeccion.map((p) => p.anio),
      y: proyeccion.map((p) => p.pred),
      line: { color: '#ffd1a5', width: 2, dash: 'dash' as const },
      marker: { color: '#ffd1a5', size: 6 },
    },
  ]

  const rfData = rfMutation.data

  return (
    <div>
      <h1 className="text-headline-lg font-sans text-[#55eff4] mb-2">Modelo y proyección</h1>
      <p className="text-body-md text-[#bac9c9] mb-6">
        Proyecciones estadísticas del puntaje global nacional.
      </p>

      {/* Model type toggle */}
      <div className="flex items-center gap-2 mb-6">
        {(['Lineal', 'Ridge'] as const).map((t) => (
          <button
            key={t}
            onClick={() => setModelType(t)}
            className={`px-4 py-2 text-label-caps font-sans uppercase tracking-[0.05em] border transition-colors duration-150 ${
              modelType === t
                ? 'bg-[#55eff4] text-[#0e1515] border-[#55eff4]'
                : 'bg-transparent text-[#bac9c9] border-[#3c494a] hover:border-[#55eff4]'
            }`}
          >
            {t}
          </button>
        ))}
        <span className="text-[10px] text-[#bac9c9] ml-2">
          Nota: ambos modelos usan el mismo endpoint de proyección.
        </span>
      </div>

      <Banner variant="warning" title="Sobre las proyecciones">
        Las proyecciones son estimaciones estadísticas basadas en tendencias históricas. No
        representan predicciones oficiales ni garantizan resultados futuros.
      </Banner>

      {/* Main chart + metrics */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6 mb-8">
        <div className="lg:col-span-2 border border-[#3c494a] bg-[#1a2121] p-6">
          <p className="text-label-caps text-[#bac9c9] uppercase tracking-[0.05em] mb-4">
            Histórico, ajuste y proyección
          </p>
          <PlotlyChart
            data={chartData}
            layout={{
              height: 360,
              xaxis: { title: { text: 'Año' }, dtick: 1 },
              yaxis: { title: { text: 'Promedio global' } },
            }}
          />
        </div>

        <div className="border border-[#3c494a] bg-[#1a2121] p-6 flex flex-col gap-5">
          <p className="text-label-caps text-[#bac9c9] uppercase tracking-[0.05em]">
            Métricas del modelo
          </p>
          {modelo?.metricas ? (
            <>
              <MetricBox label="R²" value={modelo.metricas.r2.toFixed(4)} />
              <MetricBox label="MAE" value={modelo.metricas.mae.toFixed(2)} />
              <MetricBox label="RMSE" value={modelo.metricas.rmse.toFixed(2)} />
            </>
          ) : (
            <p className="text-body-md text-[#bac9c9]">Sin métricas disponibles.</p>
          )}
          {modelo?.pred_2026 != null && (
            <div className="mt-auto border border-[#55eff4] p-4">
              <p className="text-label-caps text-[#bac9c9] uppercase tracking-[0.05em] mb-1">
                Proyección 2026
              </p>
              <p className="text-[28px] font-mono text-[#55eff4] leading-none">
                {modelo.pred_2026.toFixed(1)}
              </p>
            </div>
          )}
        </div>
      </div>

      {/* Random Forest */}
      <SectionHeader
        title="Random Forest"
        subtitle="Modelo de ensamble — requiere entrenamiento manual"
      />
      <div className="border border-[#3c494a] bg-[#1a2121] p-6 mb-8">
        <div className="mb-4">
          <button
            onClick={() => rfMutation.mutate()}
            disabled={rfMutation.isPending}
            className="px-6 py-2 bg-[#4edea3] text-[#003824] font-sans font-bold text-sm uppercase tracking-[0.05em] hover:bg-[#55eff4] transition-colors duration-150 disabled:opacity-50 disabled:cursor-not-allowed"
          >
            {rfMutation.isPending ? 'Entrenando...' : 'Entrenar Random Forest'}
          </button>
        </div>

        {rfMutation.isPending && (
          <p className="text-body-md text-[#bac9c9]">
            Entrenando modelo, esto puede tardar unos segundos...
          </p>
        )}

        {rfMutation.isError && (
          <Banner variant="warning" title="Error al entrenar">
            No se pudo completar el entrenamiento. Verificá el backend.
          </Banner>
        )}

        {rfData && (
          <div className="mt-4">
            <div className="grid grid-cols-2 lg:grid-cols-5 gap-4 mb-6">
              {[
                { label: 'R²', value: rfData.metricas.r2.toFixed(4) },
                { label: 'MAE', value: rfData.metricas.mae.toFixed(2) },
                { label: 'RMSE', value: rfData.metricas.rmse.toFixed(2) },
                { label: 'CV R² media', value: rfData.metricas.cv_r2_mean.toFixed(4) },
                { label: 'CV R² std', value: rfData.metricas.cv_r2_std.toFixed(4) },
              ].map((m) => (
                <div key={m.label} className="border border-[#3c494a] p-4">
                  <p className="text-label-caps text-[#bac9c9] uppercase tracking-[0.05em] mb-1">
                    {m.label}
                  </p>
                  <p className="text-data-lg font-mono text-[#55eff4]">{m.value}</p>
                </div>
              ))}
            </div>

            {rfData.feature_importance.length > 0 && (
              <>
                <p className="text-label-caps text-[#bac9c9] uppercase tracking-[0.05em] mb-4">
                  Importancia de variables
                </p>
                <PlotlyChart
                  data={[
                    {
                      type: 'bar',
                      orientation: 'h',
                      x: rfData.feature_importance.map((f) => f.importance),
                      y: rfData.feature_importance.map((f) => f.feature),
                      marker: { color: '#4edea3' },
                    },
                  ]}
                  layout={{
                    height: Math.max(200, rfData.feature_importance.length * 30),
                    margin: { l: 160, r: 40, t: 20, b: 40 },
                    xaxis: { title: { text: 'Importancia' } },
                    yaxis: { automargin: true },
                  }}
                />
              </>
            )}
          </div>
        )}
      </div>

      {/* Institution prediction */}
      <SectionHeader
        title="Predicción por institución"
        subtitle="Comparar la evolución real de una institución con la proyección nacional"
      />
      <div className="border border-[#3c494a] bg-[#1a2121] p-6 mb-8">
        <div className="mb-4">
          <input
            type="text"
            value={instSearch}
            onChange={(e) => { setInstSearch(e.target.value); setInstSelected(null) }}
            placeholder="Buscar institución..."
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
            <span className="text-body-md font-mono text-[#dde4e3]">{instSelected}</span>
            <button
              onClick={() => { setInstSelected(null); setInstSearch('') }}
              className="text-label-caps text-[#ffb4ab] uppercase tracking-[0.05em] hover:text-[#dde4e3] transition-colors duration-150"
            >
              Limpiar
            </button>
          </div>
        )}

        {instComparar && instSelected && (
          <PlotlyChart
            data={[
              {
                type: 'scatter',
                mode: 'lines+markers',
                name: instSelected,
                x: instComparar.institucion.map((d) => d.anio),
                y: instComparar.institucion.map((d) => d.promedio),
                line: { color: '#55eff4', width: 2 },
                marker: { color: '#55eff4', size: 6 },
              },
              {
                type: 'scatter',
                mode: 'lines',
                name: 'Promedio nacional',
                x: instComparar.nacional.map((d) => d.anio),
                y: instComparar.nacional.map((d) => d.promedio),
                line: { color: '#4edea3', width: 2, dash: 'dash' },
              },
              {
                type: 'scatter',
                mode: 'lines',
                name: 'Proyección nacional',
                x: proyeccion.map((p) => p.anio),
                y: proyeccion.map((p) => p.pred),
                line: { color: '#ffd1a5', width: 2, dash: 'dot' },
              },
            ]}
            layout={{
              height: 300,
              xaxis: { title: { text: 'Año' }, dtick: 1 },
              yaxis: { title: { text: 'Promedio' } },
            }}
          />
        )}

        {!instSelected && instResults.length === 0 && (
          <p className="text-body-md text-[#bac9c9]">
            Buscá una institución para ver su evolución y comparar con la proyección nacional.
          </p>
        )}
      </div>

      {/* Curva de aprendizaje */}
      <SectionHeader
        title="Curva de aprendizaje"
        subtitle="Comparación del error en entrenamiento vs validación"
      />
      <div className="border border-[#3c494a] bg-[#1a2121] p-6 mb-8">
        {!showLearningCurve ? (
          <button
            onClick={() => setShowLearningCurve(true)}
            className="px-6 py-2 border border-[#3c494a] text-[#bac9c9] text-label-caps uppercase tracking-[0.05em] hover:border-[#55eff4] hover:text-[#55eff4] transition-colors duration-150"
          >
            Mostrar curva de aprendizaje
          </button>
        ) : (
          <p className="text-body-md text-[#bac9c9]">
            Endpoint de curva de aprendizaje no disponible en este servidor. Para generarla usá el
            notebook de modelado en <span className="font-mono text-[#55eff4]">ETL_Saber11.ipynb</span>.
          </p>
        )}
      </div>
    </div>
  )
}
