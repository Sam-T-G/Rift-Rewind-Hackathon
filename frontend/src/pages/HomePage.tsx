import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import axios from 'axios'

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || 'https://api.riftrewind.example.com'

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

function HomePage() {
  const navigate = useNavigate()
  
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
      
      const { jobId } = response.data
      navigate(`/recap/${jobId}`)
    } catch (err: any) {
      setError(err.response?.data?.error || 'Failed to start recap generation')
      setLoading(false)
    }
  }

  return (
    <div className="home-page">
      <div className="hero-section">
        <h1 className="title">RIFT REWIND</h1>
        <p className="subtitle">
          Your Season, Your Story — AI-Powered League Recaps
        </p>
      </div>

      <div className="form-container">
        <form onSubmit={handleSubmit} className="recap-form">
          <div className="form-group">
            <label htmlFor="summoner">Summoner Name</label>
            <input
              type="text"
              id="summoner"
              value={summoner}
              onChange={(e) => setSummoner(e.target.value)}
              placeholder="Enter your summoner name"
              disabled={loading}
              required
            />
          </div>

          <div className="form-row">
            <div className="form-group">
              <label htmlFor="region">Region</label>
              <select
                id="region"
                value={region}
                onChange={(e) => setRegion(e.target.value)}
                disabled={loading}
              >
                {REGIONS.map((r) => (
                  <option key={r} value={r}>
                    {r}
                  </option>
                ))}
              </select>
            </div>

            <div className="form-group">
              <label htmlFor="matches">Matches</label>
              <input
                type="number"
                id="matches"
                value={matches}
                onChange={(e) => setMatches(Number(e.target.value))}
                min="1"
                max="20"
                disabled={loading}
              />
            </div>
          </div>

          <div className="form-group">
            <label>Narrator Persona</label>
            <div className="persona-grid">
              {PERSONAS.map((p) => (
                <button
                  key={p.id}
                  type="button"
                  className={`persona-card ${persona === p.id ? 'active' : ''}`}
                  onClick={() => setPersona(p.id)}
                  disabled={loading}
                >
                  <div className="persona-name">{p.name}</div>
                  <div className="persona-desc">{p.description}</div>
                </button>
              ))}
            </div>
          </div>

          {error && <div className="error-message">{error}</div>}

          <button type="submit" className="submit-btn" disabled={loading}>
            {loading ? 'Generating Recap...' : 'Generate Recap'}
          </button>
        </form>

        <div className="friends-link">
          <p>Want to compare with friends?</p>
          <button
            className="secondary-btn"
            onClick={() => navigate('/friends')}
            disabled={loading}
          >
            Friends Recap
          </button>
        </div>
      </div>

      <div className="features-section">
        <h2>Features</h2>
        <div className="features-grid">
          <div className="feature-card">
            <h3>Persona-Voiced Insights</h3>
            <p>Get your recap narrated by iconic League champions</p>
          </div>
          <div className="feature-card">
            <h3>AI-Powered Coaching</h3>
            <p>Actionable tips to improve your gameplay</p>
          </div>
          <div className="feature-card">
            <h3>Shareable Cards</h3>
            <p>Beautiful recap cards ready for social media</p>
          </div>
          <div className="feature-card">
            <h3>Deep Analytics</h3>
            <p>Carry index, tempo, vision, and more</p>
          </div>
        </div>
      </div>
    </div>
  )
}

export default HomePage

