// Server component wrapper for static export
import RecapPageClient from './RecapPageClient'

export default function RecapPage({ params }: { params: { slug: string[] } }) {
  // Extract jobId from slug array (e.g., ['job_123'] -> 'job_123')
  const jobId = params.slug?.[0] || ''
  return <RecapPageClient jobId={jobId} />
}
