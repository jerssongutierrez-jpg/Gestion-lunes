interface KpiItem {
  label: string
  value: string | number
  delta?: string
  deltaColor?: 'positive' | 'negative' | 'neutral'
}

interface KpiGridProps {
  items: KpiItem[]
}

export default function KpiGrid({ items }: KpiGridProps) {
  return (
    <div
      className="grid border border-[#3c494a] mb-8"
      style={{ gridTemplateColumns: `repeat(${items.length}, minmax(0, 1fr))` }}
    >
      {items.map((item, i) => (
        <div
          key={i}
          className={`p-6 ${i < items.length - 1 ? 'border-r border-[#3c494a]' : ''}`}
        >
          <p className="text-label-caps font-sans uppercase tracking-[0.05em] text-[#bac9c9] mb-2">
            {item.label}
          </p>
          <div className="flex items-baseline gap-2">
            <span className="text-data-lg font-mono text-[#55eff4]">{item.value}</span>
            {item.delta && (
              <span
                className={`text-data-sm font-mono ${
                  item.deltaColor === 'positive'
                    ? 'text-[#4edea3]'
                    : item.deltaColor === 'negative'
                    ? 'text-[#ffb4ab]'
                    : 'text-[#bac9c9]'
                }`}
              >
                {item.delta}
              </span>
            )}
          </div>
        </div>
      ))}
    </div>
  )
}
