import type { ReactNode } from 'react'

interface BannerProps {
  variant: 'info' | 'warning'
  title: string
  children: ReactNode
}

export default function Banner({ variant, title, children }: BannerProps) {
  const borderAccent = variant === 'info' ? 'border-l-[#55eff4]' : 'border-l-[#ffd1a5]'
  const titleColor   = variant === 'info' ? 'text-[#55eff4]'     : 'text-[#ffd1a5]'

  return (
    <div
      className={`bg-[#161d1d] border border-[#3c494a] border-l-4 ${borderAccent} p-4 mb-6`}
    >
      <p className={`text-label-caps font-sans uppercase tracking-[0.05em] mb-1 ${titleColor}`}>
        {title}
      </p>
      <div className="text-body-md text-[#bac9c9]">{children}</div>
    </div>
  )
}
