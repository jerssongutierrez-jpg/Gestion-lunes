import type { ReactNode } from 'react'

interface Column {
  key: string
  label: string
  render?: (value: unknown, row: Record<string, unknown>) => ReactNode
}

interface DataTableProps {
  columns: Column[]
  rows: Record<string, unknown>[]
  emptyMessage?: string
}

export default function DataTable({
  columns,
  rows,
  emptyMessage = 'Sin datos',
}: DataTableProps) {
  return (
    <div className="border border-[#3c494a] overflow-x-auto">
      <table className="w-full">
        <thead className="bg-[#242b2b]">
          <tr>
            {columns.map((col) => (
              <th
                key={col.key}
                className="px-4 py-3 text-left text-label-caps font-sans uppercase tracking-[0.05em] text-[#bac9c9]"
              >
                {col.label}
              </th>
            ))}
          </tr>
        </thead>
        <tbody className="divide-y divide-[#3c494a]">
          {rows.length === 0 ? (
            <tr>
              <td
                colSpan={columns.length}
                className="px-4 py-6 text-center text-[#bac9c9] text-body-md"
              >
                {emptyMessage}
              </td>
            </tr>
          ) : (
            rows.map((row, i) => (
              <tr
                key={i}
                className="hover:bg-[#2f3636] transition-colors duration-150"
              >
                {columns.map((col) => (
                  <td
                    key={col.key}
                    className="px-4 py-3 text-data-sm font-mono text-[#dde4e3]"
                  >
                    {col.render
                      ? col.render(row[col.key], row)
                      : String(row[col.key] ?? '')}
                  </td>
                ))}
              </tr>
            ))
          )}
        </tbody>
      </table>
    </div>
  )
}
