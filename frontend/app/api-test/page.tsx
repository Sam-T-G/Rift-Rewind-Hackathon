'use client'

import { useState } from 'react'
import axios from 'axios'

const API_BASE_URL = process.env.NEXT_PUBLIC_API_BASE_URL || 'https://api.riftrewind.example.com'

export default function ApiTestPage() {
  const [result, setResult] = useState<string>('')
  const [loading, setLoading] = useState(false)

  const testApi = async () => {
    setLoading(true)
    setResult('Testing...')
    
    try {
      const response = await axios.get(`${API_BASE_URL}/api/recap`, {
        params: {
          region: 'NA1',
          summoner: 'test',
          n: 1,
          persona: 'gangplank',
        }
      })
      
      setResult(JSON.stringify(response.data, null, 2))
    } catch (err: any) {
      setResult(`Error: ${err.message}\n\nResponse: ${JSON.stringify(err.response?.data, null, 2)}`)
    }
    
    setLoading(false)
  }

  return (
    <div className="min-h-screen max-w-4xl mx-auto px-8 py-8">
      <h1 className="text-4xl font-bold mb-4">API Test Page</h1>
      
      <div className="bg-gray-800 p-6 rounded-lg mb-6">
        <h2 className="text-xl mb-2">Configuration</h2>
        <p className="font-mono text-sm">
          API_BASE_URL: <span className="text-green-400">{API_BASE_URL}</span>
        </p>
        <p className="font-mono text-sm mt-2">
          Test Endpoint: <span className="text-blue-400">{API_BASE_URL}/api/recap</span>
        </p>
      </div>
      
      <button 
        onClick={testApi}
        disabled={loading}
        className="px-6 py-3 bg-blue-600 text-white rounded-lg hover:bg-blue-700 disabled:opacity-50"
      >
        {loading ? 'Testing...' : 'Test API Connection'}
      </button>
      
      {result && (
        <div className="mt-6 bg-gray-900 p-6 rounded-lg">
          <h2 className="text-xl mb-2">Result:</h2>
          <pre className="text-sm text-green-400 whitespace-pre-wrap font-mono overflow-auto">
            {result}
          </pre>
        </div>
      )}
      
      <div className="mt-6">
        <a href="/" className="text-blue-400 hover:underline">
          ← Back to Home
        </a>
      </div>
    </div>
  )
}

