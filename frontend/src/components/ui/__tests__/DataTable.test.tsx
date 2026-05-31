import { render, screen } from '@testing-library/react'
import { describe, it, expect } from 'vitest'
import DataTable from '../DataTable'

describe('DataTable', () => {
  const columns = [
    { key: 'nombre', label: 'Nombre' },
    { key: 'promedio', label: 'Promedio' },
  ]
  const rows = [
    { nombre: 'Colegio A', promedio: '285.3' },
    { nombre: 'Colegio B', promedio: '271.1' },
  ]

  it('renderiza encabezados de columnas', () => {
    render(<DataTable columns={columns} rows={rows} />)
    expect(screen.getByText('Nombre')).toBeInTheDocument()
    expect(screen.getByText('Promedio')).toBeInTheDocument()
  })

  it('renderiza filas de datos', () => {
    render(<DataTable columns={columns} rows={rows} />)
    expect(screen.getByText('Colegio A')).toBeInTheDocument()
    expect(screen.getByText('Colegio B')).toBeInTheDocument()
    expect(screen.getByText('285.3')).toBeInTheDocument()
  })

  it('muestra mensaje cuando no hay filas', () => {
    render(<DataTable columns={columns} rows={[]} emptyMessage="Sin resultados" />)
    expect(screen.getByText('Sin resultados')).toBeInTheDocument()
  })

  it('muestra mensaje por defecto cuando no hay filas', () => {
    render(<DataTable columns={columns} rows={[]} />)
    expect(screen.getByText('Sin datos')).toBeInTheDocument()
  })
})
