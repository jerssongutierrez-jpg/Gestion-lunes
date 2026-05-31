import { render, screen } from '@testing-library/react'
import { describe, it, expect } from 'vitest'
import SectionHeader from '../SectionHeader'

describe('SectionHeader', () => {
  it('renderiza el título', () => {
    render(<SectionHeader title="Mi sección" />)
    expect(screen.getByText('Mi sección')).toBeInTheDocument()
  })

  it('renderiza subtítulo cuando se provee', () => {
    render(<SectionHeader title="Título" subtitle="Descripción de la sección" />)
    expect(screen.getByText('Descripción de la sección')).toBeInTheDocument()
  })

  it('no renderiza subtítulo cuando no se provee', () => {
    render(<SectionHeader title="Solo título" />)
    expect(screen.queryByRole('paragraph')).not.toBeInTheDocument()
  })
})
