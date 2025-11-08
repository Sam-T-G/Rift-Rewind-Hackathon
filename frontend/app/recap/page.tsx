'use client'

import { useEffect, useState, Suspense } from 'react'
import { useRouter, useSearchParams } from 'next/navigation'
import axios from 'axios'
import MatchHistory from '../components/MatchHistory'
import ContentCarousel from '../components/ContentCarousel'

const API_BASE_URL = process.env.NEXT_PUBLIC_API_BASE_URL || 'https://api.riftrewind.example.com'

interface RecapStatus {
  jobId: string
  status: string
  results?: any
  artifacts?: {
    card: string
    quip: string
    tts: string
  }
  error?: string
}

function RecapContent() {
  const router = useRouter()
  const searchParams = useSearchParams()
  const jobId = searchParams.get('jobId') || ''
  
  const [status, setStatus] = useState<RecapStatus | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  useEffect(() => {
    // Extract jobId from URL if not in search params
    if (!jobId) {
      const pathParts = window.location.pathname.split('/')
      const jobIdFromPath = pathParts[pathParts.length - 1]
      if (jobIdFromPath && jobIdFromPath.startsWith('job_')) {
        // Update URL to use search params
        router.replace(`/recap?jobId=${jobIdFromPath}`)
        return
      }
    }

    if (!jobId) {
      setError('No job ID provided')
      setLoading(false)
      return
    }

    const checkStatus = async () => {
      try {
        const response = await axios.get(`${API_BASE_URL}/api/status/${jobId}`)
        
        // Handle API Gateway Lambda proxy response format
        let data = response.data
        if (data.body && typeof data.body === 'string') {
          data = JSON.parse(data.body)
        } else if (data.statusCode) {
          data = JSON.parse(data.body || '{}')
        }
        
        const statusData = data as RecapStatus
        setStatus(statusData)
        
        if (statusData.status === 'succeeded') {
          setLoading(false)
        } else if (statusData.status === 'failed' || statusData.status === 'timed_out' || statusData.status === 'aborted') {
          setError(statusData.error || 'Recap generation failed')
          setLoading(false)
        } else {
          setTimeout(checkStatus, 3000)
        }
      } catch (err: any) {
        setError(err.response?.data?.error || 'Failed to check status')
        setLoading(false)
      }
    }

    checkStatus()
  }, [jobId, router])

  if (loading) {
    return (
      <div className="min-h-screen max-w-6xl mx-auto px-8 py-8">
        <div className="text-center py-16 px-8">
          <div className="w-16 h-16 border-4 border-bg-tertiary border-t-accent rounded-full animate-spin mx-auto mb-8"></div>
          <h2 className="text-3xl mb-4">Generating Your Recap...</h2>
          <p className="text-text-secondary mb-4">
            Analyzing matches, computing metrics, and crafting your personalized story
          </p>
          {status && (
            <div className="text-text-secondary">
              <p>Status: {status.status}</p>
            </div>
          )}
        </div>
      </div>
    )
  }

  if (error) {
    return (
      <div className="min-h-screen max-w-6xl mx-auto px-8 py-8">
        <div className="text-center py-16 px-8">
          <h2 className="text-3xl mb-4">Something went wrong</h2>
          <p className="text-text-secondary mb-8">{error}</p>
          <button
            onClick={() => router.push('/')}
            className="px-6 py-3.5 bg-bg-secondary text-text-primary border-2 border-accent rounded-lg text-base font-semibold cursor-pointer transition-all hover:bg-accent hover:text-bg-primary"
          >
            Try Again
          </button>
        </div>
      </div>
    )
  }

  if (!status?.results) {
    return (
      <div className="min-h-screen max-w-6xl mx-auto px-8 py-8">
        <div className="text-center py-16 px-8">
          <h2 className="text-3xl mb-4">No results available</h2>
          <button
            onClick={() => router.push('/')}
            className="px-6 py-3.5 bg-bg-secondary text-text-primary border-2 border-accent rounded-lg text-base font-semibold cursor-pointer transition-all hover:bg-accent hover:text-bg-primary"
          >
            Back to Home
          </button>
        </div>
      </div>
    )
  }

  const artifacts = status.results.artifacts || []
  const firstArtifact = artifacts[0] || {}
  const personaOutput = status.results.personaOutputs?.[0] || {}
  
  // Extract quips and tips (handle both array and legacy single format)
  const quips = personaOutput.quips || [personaOutput.quip || "Your gameplay shows potential."]
  const tips = personaOutput.tips || [personaOutput.tip || "Focus on consistent improvement."]
  const focusAreas = personaOutput.focus_areas || []
  
  // Extract match data from results (passed through from metrics agent)
  const matches = status.results.matches || []

  return (
    <div className="min-h-screen max-w-7xl mx-auto px-8 py-8">
      <div className="bg-bg-tertiary rounded-2xl p-10 shadow-2xl">
        <h1 className="text-center text-accent-secondary mb-8 text-4xl">Your Recap is Ready</h1>
        
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-8 mb-8">
          {/* Left Column - Card */}
          <div>
            <h2 className="text-accent mb-4 text-2xl">Recap Card</h2>
            {firstArtifact.card_portrait ? (
              <img
                src={`${API_BASE_URL}/api/card/${jobId}_${firstArtifact.player?.replace(' ', '_').toLowerCase()}_portrait.png`}
                alt="Recap Card"
                className="w-full rounded-xl shadow-lg"
                onError={(e) => {
                  console.error('Failed to load card image:', e);
                  (e.target as HTMLImageElement).style.display = 'none';
                }}
              />
            ) : (
              <div className="w-full h-96 bg-bg-secondary rounded-xl flex items-center justify-center">
                <p className="text-text-secondary">Card generating...</p>
              </div>
            )}
            
            {firstArtifact.tts_audio && (
              <div className="bg-bg-secondary p-6 rounded-xl mt-6">
                <h3 className="text-accent mb-2 text-xl">Listen to Your Recap</h3>
                <audio
                  controls
                  className="w-full mt-2"
                  src={`${API_BASE_URL}/api/tts/${jobId}_${firstArtifact.player?.replace(' ', '_').toLowerCase()}.mp3`}
                >
                  Your browser does not support audio playback.
                </audio>
              </div>
            )}
          </div>

          {/* Right Column - Quips & Tips */}
          <div className="space-y-6">
            <ContentCarousel
              items={quips}
              labels={focusAreas}
              title="Quips"
              type="quip"
            />
            
            <ContentCarousel
              items={tips}
              labels={focusAreas}
              title="Coaching Tips"
              type="tip"
            />
          </div>
        </div>

        {/* Match History */}
        {matches && matches.length > 0 && (
          <MatchHistory matches={matches} />
        )}

        {/* Action Buttons */}
        <div className="flex flex-col md:flex-row gap-4 justify-center mt-8">
          <button
            onClick={() => window.open(`${API_BASE_URL}${status.artifacts?.card}`, '_blank')}
            className="px-8 py-4 bg-gradient-success text-bg-primary border-none rounded-lg text-base font-bold cursor-pointer transition-all hover:-translate-y-0.5 hover:shadow-[0_8px_24px_rgba(0,255,136,0.4)]"
          >
            Download Card
          </button>
          <button
            onClick={() => router.push('/')}
            className="px-6 py-3.5 bg-bg-secondary text-text-primary border-2 border-accent rounded-lg text-base font-semibold cursor-pointer transition-all hover:bg-accent hover:text-bg-primary"
          >
            Generate Another
          </button>
        </div>
      </div>
    </div>
  )
}

export default function RecapPage() {
  return (
    <Suspense fallback={
      <div className="min-h-screen max-w-6xl mx-auto px-8 py-8">
        <div className="text-center py-16 px-8">
          <div className="w-16 h-16 border-4 border-bg-tertiary border-t-accent rounded-full animate-spin mx-auto mb-8"></div>
          <h2 className="text-3xl mb-4">Loading...</h2>
        </div>
      </div>
    }>
      <RecapContent />
    </Suspense>
  )
}

