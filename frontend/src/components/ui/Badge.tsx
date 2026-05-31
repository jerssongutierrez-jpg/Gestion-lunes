type NivelDesempeno = 'A' | 'A-' | 'B' | 'C'

const NIVEL_STYLES: Record<NivelDesempeno, string> = {
  'A':  'bg-[#14532d] text-[#4ade80]',
  'A-': 'bg-[#134e4a] text-[#2dd4bf]',
  'B':  'bg-[#451a03] text-[#fbbf24]',
  'C':  'bg-[#450a0a] text-[#f87171]',
}

export default function Badge({ nivel }: { nivel: NivelDesempeno }) {
  return (
    <span
      className={`inline-block font-mono text-[11px] font-bold px-2 py-0.5 rounded-[2px] ${NIVEL_STYLES[nivel]}`}
    >
      {nivel}
    </span>
  )
}
