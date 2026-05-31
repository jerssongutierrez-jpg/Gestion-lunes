import { render, screen } from '@testing-library/react'
import { describe, it, expect } from 'vitest'
import Banner from '../Banner'

describe('Banner', () => {
  it('renderiza variante info con título y contenido', () => {
    render(
      <Banner variant="info" title="Análisis histórico 2014">
        Texto de descripción
      </Banner>
    )
    expect(screen.getByText('Análisis histórico 2014')).toBeInTheDocument()
    expect(screen.getByText('Texto de descripción')).toBeInTheDocument()
  })

  it('renderiza variante warning', () => {
    render(
      <Banner variant="warning" title="Advertencia">
        Contenido de advertencia
      </Banner>
    )
    expect(screen.getByText('Advertencia')).toBeInTheDocument()
    expect(screen.getByText('Contenido de advertencia')).toBeInTheDocument()
  })
})
