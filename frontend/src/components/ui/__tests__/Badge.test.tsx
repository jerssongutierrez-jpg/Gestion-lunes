import { render, screen } from '@testing-library/react'
import { describe, it, expect } from 'vitest'
import Badge from '../Badge'

describe('Badge', () => {
  it.each(['A', 'A-', 'B', 'C'] as const)('renderiza nivel %s', (nivel) => {
    render(<Badge nivel={nivel} />)
    expect(screen.getByText(nivel)).toBeInTheDocument()
  })
})
