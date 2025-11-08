'use client'

import { useState } from 'react'

interface MatchData {
  matchId: string
  champion: string
  win: boolean
  stats: {
    k: number
    d: number
    a: number
    cs10: number
    csPerMin: number
    dmgShare: number
    kp: number
    visionScore: number
  }
  gameDuration: number
}

interface MatchHistoryProps {
  matches: MatchData[]
}

export default function MatchHistory({ matches }: MatchHistoryProps) {
  const [expanded, setExpanded] = useState(false)
  
  const displayedMatches = expanded ? matches : matches.slice(0, 3)
  
  const formatDuration = (seconds: number) => {
    const mins = Math.floor(seconds / 60)
    const secs = seconds % 60
    return `${mins}:${secs.toString().padStart(2, '0')}`
  }
  
  const formatKDA = (k: number, d: number, a: number) => {
    const kda = d === 0 ? (k + a).toFixed(1) : ((k + a) / d).toFixed(2)
    return { text: `${k}/${d}/${a}`, kda: parseFloat(kda) }
  }
  
  return (
    <div className="bg-bg-tertiary rounded-2xl p-8 mt-8">
      <h2 className="text-accent mb-6 text-3xl">Match History</h2>
      
      <div className="space-y-3">
        {displayedMatches.map((match, idx) => {
          const { text: kdaText, kda } = formatKDA(
            match.stats.k,
            match.stats.d,
            match.stats.a
          )
          
          return (
            <div
              key={match.matchId}
              className={`bg-bg-secondary rounded-xl p-4 border-l-4 ${
                match.win ? 'border-success' : 'border-error'
              }`}
            >
              <div className="grid grid-cols-1 md:grid-cols-5 gap-4 items-center">
                {/* Champion & Result */}
                <div>
                  <div className="text-lg font-bold text-text-primary">
                    {match.champion}
                  </div>
                  <div className={`text-sm ${match.win ? 'text-success' : 'text-error'}`}>
                    {match.win ? 'Victory' : 'Defeat'}
                  </div>
                  <div className="text-xs text-text-secondary">
                    {formatDuration(match.gameDuration)}
                  </div>
                </div>
                
                {/* KDA */}
                <div className="text-center">
                  <div className="text-text-secondary text-xs mb-1">KDA</div>
                  <div className="text-text-primary font-semibold">{kdaText}</div>
                  <div className={`text-xs ${
                    kda >= 3 ? 'text-success' : kda >= 2 ? 'text-accent' : 'text-text-secondary'
                  }`}>
                    {kda.toFixed(2)} ratio
                  </div>
                </div>
                
                {/* CS */}
                <div className="text-center">
                  <div className="text-text-secondary text-xs mb-1">Farm</div>
                  <div className="text-text-primary font-semibold">
                    {match.stats.cs10.toFixed(0)}@10
                  </div>
                  <div className="text-xs text-text-secondary">
                    {match.stats.csPerMin.toFixed(1)}/min
                  </div>
                </div>
                
                {/* Damage & KP */}
                <div className="text-center">
                  <div className="text-text-secondary text-xs mb-1">Impact</div>
                  <div className="text-text-primary font-semibold">
                    {(match.stats.dmgShare * 100).toFixed(1)}% DMG
                  </div>
                  <div className="text-xs text-text-secondary">
                    {(match.stats.kp * 100).toFixed(0)}% KP
                  </div>
                </div>
                
                {/* Vision */}
                <div className="text-center">
                  <div className="text-text-secondary text-xs mb-1">Vision</div>
                  <div className="text-text-primary font-semibold">
                    {match.stats.visionScore}
                  </div>
                  <div className="text-xs text-text-secondary">
                    {(match.stats.visionScore / (match.gameDuration / 60)).toFixed(1)}/min
                  </div>
                </div>
              </div>
            </div>
          )
        })}
      </div>
      
      {matches.length > 3 && (
        <button
          onClick={() => setExpanded(!expanded)}
          className="mt-4 w-full py-3 bg-bg-secondary text-accent border border-accent rounded-lg text-sm font-semibold hover:bg-accent hover:text-bg-primary transition-all"
        >
          {expanded ? 'Show Less' : `Show All ${matches.length} Matches`}
        </button>
      )}
    </div>
  )
}


