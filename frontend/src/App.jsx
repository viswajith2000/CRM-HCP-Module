import { useEffect, useState } from 'react'
import { useDispatch, useSelector } from 'react-redux'
import { fetchHcps } from './store/hcpsSlice'
import { fetchInteractions, fetchFollowUps } from './store/interactionsSlice'
import Header from './components/Header'
import LogInteractionForm from './components/LogInteractionForm'
import ChatInterface from './components/ChatInterface'
import InteractionList from './components/InteractionList'
import EditInteractionModal from './components/EditInteractionModal'

export default function App() {
  const dispatch = useDispatch()
  const [mode, setMode] = useState('form') // 'form' | 'chat'
  const lastDataChange = useSelector((s) => s.chat.lastDataChange)
  const editing = useSelector((s) => s.interactions.editing)

  // Initial load
  useEffect(() => {
    dispatch(fetchHcps())
    dispatch(fetchInteractions())
    dispatch(fetchFollowUps())
  }, [dispatch])

  // Refresh lists whenever the AI agent logged/edited something via chat
  useEffect(() => {
    if (lastDataChange) {
      dispatch(fetchInteractions())
      dispatch(fetchFollowUps())
    }
  }, [lastDataChange, dispatch])

  return (
    <div className="app">
      <Header />
      <main className="layout">
        <section className="panel log-panel">
          <div className="panel-head">
            <div>
              <h2>Log Interaction</h2>
              <p className="muted">Record your HCP engagement using a form or the AI assistant</p>
            </div>
            <div className="mode-toggle" role="tablist">
              <button
                role="tab"
                aria-selected={mode === 'form'}
                className={mode === 'form' ? 'active' : ''}
                onClick={() => setMode('form')}
              >
                📋 Structured Form
              </button>
              <button
                role="tab"
                aria-selected={mode === 'chat'}
                className={mode === 'chat' ? 'active' : ''}
                onClick={() => setMode('chat')}
              >
                💬 AI Assistant
              </button>
            </div>
          </div>
          {mode === 'form' ? <LogInteractionForm /> : <ChatInterface />}
        </section>

        <section className="panel list-panel">
          <InteractionList />
        </section>
      </main>
      {editing && <EditInteractionModal />}
    </div>
  )
}
