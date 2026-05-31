import { render, screen } from '@testing-library/react'
import { describe, it, expect } from 'vitest'
import KpiGrid from '../KpiGrid'

describe('KpiGrid', () => {
  const items = [
    { label: 'Total estudiantes', value: '5,720,733' },
    { label: 'Promedio global', value: '253.4', delta: '+2.1', deltaColor: 'positive' as const },
    { label: 'Rango de años', value: '2010–2022' },
    { label: 'Instituciones', value: '11,541' },
  ]

  it('renderiza todos los labels', () => {
    render(<KpiGrid items={items} />)
    expect(screen.getByText('Total estudiantes')).toBeInTheDocument()
    expect(screen.getByText('Promedio global')).toBeInTheDocument()
    expect(screen.getByText('Rango de años')).toBeInTheDocument()
    expect(screen.getByText('Instituciones')).toBeInTheDocument()
  })

  it('renderiza todos los valores', () => {
    render(<KpiGrid items={items} />)
    expect(screen.getByText('5,720,733')).toBeInTheDocument()
    expect(screen.getByText('253.4')).toBeInTheDocument()
  })

  it('renderiza delta cuando se provee', () => {
    render(<KpiGrid items={items} />)
    expect(screen.getByText('+2.1')).toBeInTheDocument()
  })

  it('renderiza sin delta cuando no se provee', () => {
    render(<KpiGrid items={[{ label: 'Test', value: '100' }]} />)
    expect(screen.getByText('Test')).toBeInTheDocument()
    expect(screen.getByText('100')).toBeInTheDocument()
  })
})
