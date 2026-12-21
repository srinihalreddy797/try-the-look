export default function ComingSoon({ title, phase }: { title: string; phase?: number }) {
  return (
    <div className="py-20 text-center">
      <h1 className="font-display text-5xl">{title}</h1>
      {phase && <p className="mt-4 text-muted">This page will be built in Phase {phase}.</p>}
    </div>
  )
}
