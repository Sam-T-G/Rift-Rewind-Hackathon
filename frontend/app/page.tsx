'use client'

import { useState } from 'react'
import { useRouter } from 'next/navigation'
import axios from 'axios'

const API_BASE_URL = process.env.NEXT_PUBLIC_API_BASE_URL || 'https://api.riftrewind.example.com'

const REGIONS = [
  'NA1', 'EUW1', 'EUN1', 'KR', 'BR1', 'JP1',
  'LA1', 'LA2', 'OC1', 'TR1', 'RU'
]

const PERSONAS = [
  { id: 'gangplank', name: 'Gangplank', description: 'Sardonic pirate swagger' },
  { id: 'ahri', name: 'Ahri', description: 'Charming, teasing wisdom' },
  { id: 'thresh', name: 'Thresh', description: 'Ominous, poetic chains' },
  { id: 'garen', name: 'Garen', description: 'Noble, direct coaching' },
]

export default function HomePage() {
  const router = useRouter()
  
  const [summoner, setSummoner] = useState('')
  const [region, setRegion] = useState('NA1')
  const [matches, setMatches] = useState(10)
  const [persona, setPersona] = useState('gangplank')
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    
    if (!summoner.trim()) {
      setError('Please enter a summoner name')
      return
    }
    
    setLoading(true)
    setError('')
    
    try {
      const response = await axios.get(`${API_BASE_URL}/api/recap`, {
        params: {
          region,
          summoner: summoner.trim(),
          n: matches,
          persona,
        }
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
      let errorMessage = 'Failed to start recap generation'
      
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
          RIFT REWIND
        </h1>
        <p className="text-xl text-text-secondary font-light">
          Your Season, Your Story — AI-Powered League Recaps
        </p>
      </div>

      <div className="bg-bg-tertiary rounded-2xl p-10 shadow-2xl mb-12">
        <form onSubmit={handleSubmit} className="flex flex-col gap-6">
          <div className="flex flex-col gap-2">
            <label htmlFor="summoner" className="text-sm font-semibold uppercase tracking-wider text-accent">
              Summoner Name
            </label>
            <input
              type="text"
              id="summoner"
              value={summoner}
              onChange={(e) => setSummoner(e.target.value)}
              placeholder="Enter your summoner name"
              disabled={loading}
              required
              className="px-4 py-3.5 bg-bg-secondary border-2 border-transparent rounded-lg text-text-primary text-base transition-all focus:outline-none focus:border-accent"
            />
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

          <div className="flex flex-col gap-2">
            <label className="text-sm font-semibold uppercase tracking-wider text-accent">
              Narrator Persona
            </label>
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4 mt-2">
              {PERSONAS.map((p) => (
                <button
                  key={p.id}
                  type="button"
                  onClick={() => setPersona(p.id)}
                  disabled={loading}
                  className={`p-5 bg-bg-secondary border-2 rounded-lg text-left transition-all ${
                    persona === p.id
                      ? 'border-accent bg-gradient-to-br from-bg-secondary to-accent/10'
                      : 'border-transparent hover:border-accent hover:-translate-y-0.5'
                  }`}
                >
                  <div className="font-bold text-lg mb-1">{p.name}</div>
                  <div className="text-sm text-text-secondary">{p.description}</div>
                </button>
              ))}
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
            {loading ? 'Generating Recap...' : 'Generate Recap'}
          </button>
        </form>

        <div className="text-center py-8 flex flex-col gap-4 items-center">
          <p>Want to compare with friends?</p>
          <button
            onClick={() => router.push('/friends')}
            disabled={loading}
            className="px-6 py-3.5 bg-bg-secondary text-text-primary border-2 border-accent rounded-lg text-base font-semibold cursor-pointer transition-all hover:bg-accent hover:text-bg-primary disabled:opacity-60 disabled:cursor-not-allowed"
          >
            Friends Recap
          </button>
        </div>
      </div>

      <div className="py-12">
        <h2 className="text-center text-4xl mb-8 text-accent-secondary">Features</h2>
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-8">
          <div className="bg-bg-tertiary p-8 rounded-xl border-2 border-transparent transition-all hover:border-accent hover:-translate-y-1">
            <h3 className="text-accent mb-3 text-xl">Persona-Voiced Insights</h3>
            <p className="text-text-secondary text-sm">Get your recap narrated by iconic League champions</p>
          </div>
          <div className="bg-bg-tertiary p-8 rounded-xl border-2 border-transparent transition-all hover:border-accent hover:-translate-y-1">
            <h3 className="text-accent mb-3 text-xl">AI-Powered Coaching</h3>
            <p className="text-text-secondary text-sm">Actionable tips to improve your gameplay</p>
          </div>
          <div className="bg-bg-tertiary p-8 rounded-xl border-2 border-transparent transition-all hover:border-accent hover:-translate-y-1">
            <h3 className="text-accent mb-3 text-xl">Shareable Cards</h3>
            <p className="text-text-secondary text-sm">Beautiful recap cards ready for social media</p>
          </div>
          <div className="bg-bg-tertiary p-8 rounded-xl border-2 border-transparent transition-all hover:border-accent hover:-translate-y-1">
            <h3 className="text-accent mb-3 text-xl">Deep Analytics</h3>
            <p className="text-text-secondary text-sm">Carry index, tempo, vision, and more</p>
          </div>
        </div>
      </div>
    </div>
  )
}

