import { BrowserRouter, Routes, Route } from 'react-router-dom'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import Layout from './components/layout/Layout'
import ResumenEjecutivo from './pages/ResumenEjecutivo'
import Tendencias from './pages/Tendencias'
import Geografia from './pages/Geografia'
import Instituciones from './pages/Instituciones'
import DesempenoPorArea from './pages/DesempenoPorArea'
import EquidadFactores from './pages/EquidadFactores'
import ModeloProyeccion from './pages/ModeloProyeccion'
import Exportar from './pages/Exportar'

const queryClient = new QueryClient({
  defaultOptions: {
    queries: { staleTime: 1000 * 60 * 5, retry: 1 },
  },
})

export default function App() {
  return (
    <QueryClientProvider client={queryClient}>
      <BrowserRouter>
        <Routes>
          <Route path="/" element={<Layout />}>
            <Route index element={<ResumenEjecutivo />} />
            <Route path="tendencias"    element={<Tendencias />} />
            <Route path="geografia"     element={<Geografia />} />
            <Route path="instituciones" element={<Instituciones />} />
            <Route path="areas"         element={<DesempenoPorArea />} />
            <Route path="equidad"       element={<EquidadFactores />} />
            <Route path="modelo"        element={<ModeloProyeccion />} />
            <Route path="exportar"      element={<Exportar />} />
          </Route>
        </Routes>
      </BrowserRouter>
    </QueryClientProvider>
  )
}
