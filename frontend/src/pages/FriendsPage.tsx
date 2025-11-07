import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import axios from 'axios'

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || 'https://api.riftrewind.example.com'

const REGIONS = [
  'NA1', 'EUW1', 'EUN1', 'KR', 'BR1', 'JP1',
  'LA1', 'LA2', 'OC1', 'TR1', 'RU'
]

function FriendsPage() {
  const navigate = useNavigate()
  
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
      
      const { jobId } = response.data
      navigate(`/recap/${jobId}`)
    } catch (err: any) {
      setError(err.response?.data?.error || 'Failed to start friends recap')
      setLoading(false)
    }
  }

  return (
    <div className="friends-page">
      <div className="hero-section">
        <h1 className="title">FRIENDS RECAP</h1>
        <p className="subtitle">
          Compare performance and synergy with your squad
        </p>
      </div>

      <div className="form-container">
        <form onSubmit={handleSubmit} className="recap-form">
          <div className="summoners-section">
            <label>Summoner Names (2-5 players)</label>
            {summoners.map((summoner, index) => (
              <div key={index} className="summoner-row">
                <input
                  type="text"
                  value={summoner}
                  onChange={(e) => updateSummoner(index, e.target.value)}
                  placeholder={`Summoner ${index + 1}`}
                  disabled={loading}
                />
                {summoners.length > 2 && (
                  <button
                    type="button"
                    onClick={() => removeSummoner(index)}
                    className="remove-btn"
                    disabled={loading}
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
                className="add-btn"
                disabled={loading}
              >
                Add Summoner
              </button>
            )}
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

          {error && <div className="error-message">{error}</div>}

          <button type="submit" className="submit-btn" disabled={loading}>
            {loading ? 'Generating Recap...' : 'Generate Friends Recap'}
          </button>
        </form>

        <button
          className="back-link"
          onClick={() => navigate('/')}
          disabled={loading}
        >
          Back to Solo Recap
        </button>
      </div>
    </div>
  )
}

export default FriendsPage

