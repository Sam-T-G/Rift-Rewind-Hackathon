// Server component wrapper for static export
import RecapPageClient from './RecapPageClient'

// Required for static export with dynamic routes
export function generateStaticParams() {
  return []
}

export default function RecapPage({ params }: { params: { jobId: string } }) {
  return <RecapPageClient jobId={params.jobId} />
}
