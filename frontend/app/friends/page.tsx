'use client'

import { useState } from 'react'
import { useRouter } from 'next/navigation'
import axios from 'axios'

const API_BASE_URL = process.env.NEXT_PUBLIC_API_BASE_URL || 'https://api.riftrewind.example.com'

const REGIONS = [
  'NA1', 'EUW1', 'EUN1', 'KR', 'BR1', 'JP1',
  'LA1', 'LA2', 'OC1', 'TR1', 'RU'
]

export default function FriendsPage() {
  const router = useRouter()
  
  const [summoners, setSummoners] = useState(['', ''])
  const [region, setRegion] = useState('NA1')
  const [matches, setMatches] = useState(10)
  const [persona, setPersona] = useState('gangplank')
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')

  const addSummoner = () => {
    if (summoners.length < 5) {
      setSummoners([...summoners, ''])
    }
  }

  const removeSummoner = (index: number) => {
    if (summoners.length > 2) {
      setSummoners(summoners.filter((_, i) => i !== index))
    }
  }

  const updateSummoner = (index: number, value: string) => {
    const newSummoners = [...summoners]
    newSummoners[index] = value
    setSummoners(newSummoners)
  }

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    
    const validSummoners = summoners.filter(s => s.trim())
    
    if (validSummoners.length < 2) {
      setError('Please enter at least 2 summoner names')
      return
    }
    
    setLoading(true)
    setError('')
    
    try {
      const response = await axios.post(`${API_BASE_URL}/api/recap/friends`, {
        region,
        summoners: validSummoners,
        n_matches: matches,
        persona,
      })
      
      // Handle API Gateway Lambda proxy response format
      let data = response.data
      if (data.body && typeof data.body === 'string') {
        data = JSON.parse(data.body)
      }
      
      const { jobId } = data
      if (!jobId) {
        throw new Error('No jobId in response')
      }
      
        router.push(`/recap?jobId=${jobId}`)
    } catch (err: any) {
      let errorMessage = 'Failed to start friends recap'
      
      if (err.code === 'ERR_NETWORK' || err.message?.includes('Network Error')) {
        errorMessage = 'Cannot connect to API. Please ensure the backend is deployed and NEXT_PUBLIC_API_BASE_URL is configured.'
      } else if (err.response?.status === 404) {
        errorMessage = 'API endpoint not found. Please check your NEXT_PUBLIC_API_BASE_URL configuration.'
      } else if (err.response?.data?.error) {
        errorMessage = err.response.data.error
      } else if (API_BASE_URL.includes('example.com')) {
        errorMessage = 'Backend not configured. Please set NEXT_PUBLIC_API_BASE_URL environment variable or deploy the backend to AWS.'
      }
      
      setError(errorMessage)
      setLoading(false)
    }
  }

  return (
    <div className="min-h-screen max-w-6xl mx-auto px-8 py-8">
      <div className="text-center py-12 mb-8">
        <h1 className="text-6xl md:text-7xl font-black tracking-wider mb-4 text-gradient">
          FRIENDS RECAP
        </h1>
        <p className="text-xl text-text-secondary font-light">
          Compare performance and synergy with your squad
        </p>
      </div>

      <div className="bg-bg-tertiary rounded-2xl p-10 shadow-2xl">
        <form onSubmit={handleSubmit} className="flex flex-col gap-6">
          <div className="flex flex-col gap-4">
            <label className="text-sm font-semibold uppercase tracking-wider text-accent">
              Summoner Names (2-5 players)
            </label>
            {summoners.map((summoner, index) => (
              <div key={index} className="flex gap-4 items-center">
                <input
                  type="text"
                  value={summoner}
                  onChange={(e) => updateSummoner(index, e.target.value)}
                  placeholder={`Summoner ${index + 1}`}
                  disabled={loading}
                  className="flex-1 px-4 py-3.5 bg-bg-secondary border-2 border-transparent rounded-lg text-text-primary text-base transition-all focus:outline-none focus:border-accent"
                />
                {summoners.length > 2 && (
                  <button
                    type="button"
                    onClick={() => removeSummoner(index)}
                    disabled={loading}
                    className="px-6 py-3.5 bg-bg-secondary border-2 border-error text-error rounded-lg font-semibold transition-all hover:bg-error hover:text-text-primary disabled:opacity-60 disabled:cursor-not-allowed"
                  >
                    Remove
                  </button>
                )}
              </div>
            ))}
            {summoners.length < 5 && (
              <button
                type="button"
                onClick={addSummoner}
                disabled={loading}
                className="w-fit px-6 py-3.5 bg-bg-secondary border-2 border-success text-success rounded-lg font-semibold transition-all hover:bg-success hover:text-bg-primary disabled:opacity-60 disabled:cursor-not-allowed"
              >
                Add Summoner
              </button>
            )}
          </div>

          <div className="grid grid-cols-1 md:grid-cols-[2fr_1fr] gap-4">
            <div className="flex flex-col gap-2">
              <label htmlFor="region" className="text-sm font-semibold uppercase tracking-wider text-accent">
                Region
              </label>
              <select
                id="region"
                value={region}
                onChange={(e) => setRegion(e.target.value)}
                disabled={loading}
                className="px-4 py-3.5 bg-bg-secondary border-2 border-transparent rounded-lg text-text-primary text-base transition-all focus:outline-none focus:border-accent"
              >
                {REGIONS.map((r) => (
                  <option key={r} value={r}>
                    {r}
                  </option>
                ))}
              </select>
            </div>

            <div className="flex flex-col gap-2">
              <label htmlFor="matches" className="text-sm font-semibold uppercase tracking-wider text-accent">
                Matches
              </label>
              <input
                type="number"
                id="matches"
                value={matches}
                onChange={(e) => setMatches(Number(e.target.value))}
                min="1"
                max="20"
                disabled={loading}
                className="px-4 py-3.5 bg-bg-secondary border-2 border-transparent rounded-lg text-text-primary text-base transition-all focus:outline-none focus:border-accent"
              />
            </div>
          </div>

          {error && (
            <div className="p-4 bg-error/10 border-2 border-error rounded-lg text-error font-semibold">
              {error}
            </div>
          )}

          <button
            type="submit"
            disabled={loading}
            className="px-8 py-4 bg-gradient-accent text-bg-primary border-none rounded-lg text-lg font-bold cursor-pointer transition-all uppercase tracking-wider hover:-translate-y-0.5 hover:shadow-[0_8px_24px_rgba(0,217,255,0.4)] disabled:opacity-60 disabled:cursor-not-allowed"
          >
            {loading ? 'Generating Recap...' : 'Generate Friends Recap'}
          </button>
        </form>

        <button
          onClick={() => router.push('/')}
          disabled={loading}
          className="bg-transparent border-none text-accent cursor-pointer text-base mt-4 p-2 disabled:opacity-60 disabled:cursor-not-allowed"
        >
          Back to Solo Recap
        </button>
      </div>
    </div>
  )
}

