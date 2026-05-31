import PlotlyImport from 'react-plotly.js'
import type { Data, Layout, Config } from 'plotly.js'
import type { PlotParams } from 'react-plotly.js'

// CJS/ESM interop: Vite puede envolver el módulo en { default: ... }
// eslint-disable-next-line @typescript-eslint/no-explicit-any
const Plot = ((PlotlyImport as unknown as { default?: React.ComponentType<PlotParams> }).default ?? PlotlyImport) as React.ComponentType<PlotParams>

const STITCH_LAYOUT: Partial<Layout> = {
  paper_bgcolor: '#1a2121',
  plot_bgcolor:  '#1a2121',
  font: { family: 'Geist Mono', color: '#dde4e3', size: 12 },
  xaxis: {
    gridcolor: '#3c494a',
    linecolor: '#3c494a',
    tickfont: { family: 'Geist Mono', size: 11 },
  },
  yaxis: {
    gridcolor: '#3c494a',
    linecolor: '#3c494a',
    tickfont: { family: 'Geist Mono', size: 11 },
  },
  colorway: ['#55eff4', '#4edea3', '#ffd1a5', '#ffb4ab', '#27d2d7', '#38dbe0'],
  legend: {
    bgcolor: '#242b2b',
    bordercolor: '#3c494a',
    borderwidth: 1,
    font: { family: 'Geist Sans', size: 11 },
  },
  margin: { l: 48, r: 16, t: 40, b: 40 },
}

interface PlotlyChartProps {
  data: Data[]
  layout?: Partial<Layout>
  config?: Partial<Config>
  className?: string
}

export default function PlotlyChart({
  data,
  layout = {},
  config = {},
  className,
}: PlotlyChartProps) {
  const mergedLayout: Partial<Layout> = {
    ...STITCH_LAYOUT,
    ...layout,
    xaxis: { ...STITCH_LAYOUT.xaxis, ...layout.xaxis },
    yaxis: { ...STITCH_LAYOUT.yaxis, ...layout.yaxis },
    font:  { ...STITCH_LAYOUT.font,  ...layout.font },
    legend: { ...STITCH_LAYOUT.legend, ...layout.legend },
    margin: { ...STITCH_LAYOUT.margin, ...layout.margin },
  }

  return (
    <Plot
      data={data}
      layout={mergedLayout}
      config={{
        displayModeBar: true,
        displaylogo: false,
        responsive: true,
        ...config,
      }}
      style={{ width: '100%' }}
      className={className}
      useResizeHandler
    />
  )
}
