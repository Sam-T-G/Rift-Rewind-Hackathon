import { Routes, Route } from 'react-router-dom'
import HomePage from './pages/HomePage'
import RecapPage from './pages/RecapPage'
import FriendsPage from './pages/FriendsPage'

function App() {
  return (
    <div className="app">
      <Routes>
        <Route path="/" element={<HomePage />} />
        <Route path="/recap/:jobId" element={<RecapPage />} />
        <Route path="/friends" element={<FriendsPage />} />
      </Routes>
    </div>
  )
}

export default App

