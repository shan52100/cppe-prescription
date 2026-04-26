import { useState, useEffect } from 'react'
import { healthCheck } from './services/api'
import LandingPage from './components/LandingPage'
import AgentSession from './components/AgentSession'

export type AgentMode = 'anam' | 'cartesia'
type View = 'landing' | 'session'

export default function App() {
  const [view, setView] = useState<View>('landing')
  const [serverStatus, setServerStatus] = useState<string>('checking')
  const [agentMode, setAgentMode] = useState<AgentMode>('cartesia')

  useEffect(() => {
    healthCheck()
      .then(() => setServerStatus('connected'))
      .catch(() => setServerStatus('disconnected'))
  }, [])

  if (view === 'session') {
    return (
      <AgentSession
        agentMode={agentMode}
        onDisconnect={() => setView('landing')}
      />
    )
  }

  return (
    <LandingPage
      onStart={() => setView('session')}
      serverStatus={serverStatus}
      agentMode={agentMode}
      onModeChange={setAgentMode}
    />
  )
}
