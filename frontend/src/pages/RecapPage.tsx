import { useEffect, useState } from 'react'
import { useParams } from 'react-router-dom'
import axios from 'axios'

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || 'https://api.riftrewind.example.com'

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

function RecapPage() {
  const { jobId } = useParams<{ jobId: string }>()
  const [status, setStatus] = useState<RecapStatus | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  useEffect(() => {
    if (!jobId) return

    const checkStatus = async () => {
      try {
        const response = await axios.get(`${API_BASE_URL}/api/status/${jobId}`)
        const data = response.data as RecapStatus
        
        setStatus(data)
        
        if (data.status === 'succeeded') {
          setLoading(false)
        } else if (data.status === 'failed' || data.status === 'timed_out' || data.status === 'aborted') {
          setError(data.error || 'Recap generation failed')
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
  }, [jobId])

  if (loading) {
    return (
      <div className="recap-page">
        <div className="loading-container">
          <div className="spinner"></div>
          <h2>Generating Your Recap...</h2>
          <p>Analyzing matches, computing metrics, and crafting your personalized story</p>
          {status && (
            <div className="status-info">
              <p>Status: {status.status}</p>
            </div>
          )}
        </div>
      </div>
    )
  }

  if (error) {
    return (
      <div className="recap-page">
        <div className="error-container">
          <h2>Something went wrong</h2>
          <p>{error}</p>
          <button onClick={() => window.location.href = '/'}>
            Try Again
          </button>
        </div>
      </div>
    )
  }

  if (!status?.results) {
    return (
      <div className="recap-page">
        <div className="error-container">
          <h2>No results available</h2>
          <button onClick={() => window.location.href = '/'}>
            Back to Home
          </button>
        </div>
      </div>
    )
  }

  const artifacts = status.results.artifacts || []
  const firstArtifact = artifacts[0] || {}

  return (
    <div className="recap-page">
      <div className="recap-container">
        <h1>Your Recap is Ready</h1>
        
        <div className="recap-content">
          <div className="card-section">
            <h2>Recap Card</h2>
            {firstArtifact.card_portrait && (
              <img
                src={`${API_BASE_URL}/api/card/${jobId}_${firstArtifact.player?.replace(' ', '_').toLowerCase()}_portrait.png`}
                alt="Recap Card"
                className="recap-card"
              />
            )}
          </div>

          <div className="text-section">
            <div className="quip-box">
              <h3>Quip</h3>
              <p className="quip-text">{status.results.personaOutputs?.[0]?.quip}</p>
            </div>

            <div className="tip-box">
              <h3>Coaching Tip</h3>
              <p className="tip-text">{status.results.personaOutputs?.[0]?.tip}</p>
            </div>

            {firstArtifact.tts_audio && (
              <div className="audio-section">
                <h3>Listen to Your Recap</h3>
                <audio
                  controls
                  src={`${API_BASE_URL}/api/tts/${jobId}_${firstArtifact.player?.replace(' ', '_').toLowerCase()}.mp3`}
                >
                  Your browser does not support audio playback.
                </audio>
              </div>
            )}
          </div>
        </div>

        <div className="actions">
          <button
            className="download-btn"
            onClick={() => window.open(`${API_BASE_URL}${status.artifacts?.card}`, '_blank')}
          >
            Download Card
          </button>
          <button
            className="secondary-btn"
            onClick={() => window.location.href = '/'}
          >
            Generate Another
          </button>
        </div>
      </div>
    </div>
  )
}

export default RecapPage

