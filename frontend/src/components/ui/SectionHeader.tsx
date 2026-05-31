interface SectionHeaderProps {
  title: string
  subtitle?: string
}

export default function SectionHeader({ title, subtitle }: SectionHeaderProps) {
  return (
    <div className="mb-6 pb-4 border-b border-[#3c494a]">
      <h2 className="text-headline-md font-sans text-[#dde4e3]">{title}</h2>
      {subtitle && (
        <p className="mt-1 text-body-md text-[#bac9c9]">{subtitle}</p>
      )}
    </div>
  )
}
