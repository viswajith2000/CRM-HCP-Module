import { useEffect, useRef, useState } from 'react'
import { useDispatch, useSelector } from 'react-redux'
import { sendMessage } from '../store/chatSlice'

const SUGGESTIONS = [
  'Met Dr. Asha Menon today, discussed CardioPlus. She was very positive, wants trial data. Follow up next week.',
  'Show my last 5 interactions',
  'Change the sentiment of interaction 1 to Positive',
  'Schedule a follow-up with Dr. Rajesh Kumar tomorrow to share the oncology brochure',
  'Give me my CRM stats',
]

export default function ChatInterface() {
  const dispatch = useDispatch()
  const { messages, status } = useSelector((s) => s.chat)
  const [input, setInput] = useState('')
  const bottomRef = useRef(null)

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [messages, status])

  const send = (text) => {
    const message = (text ?? input).trim()
    if (!message || status === 'loading') return
    dispatch(sendMessage(message))
    setInput('')
  }

  return (
    <div className="chat">
      <div className="chat-messages">
        {messages.map((m, i) => (
          <div key={i} className={`bubble-row ${m.role}`}>
            <div className={`bubble ${m.role}`}>
              <p>{m.text}</p>
              {m.tools?.length > 0 && (
                <div className="tool-chips">
                  {m.tools.map((t, j) => (
                    <span key={j} className="chip">🔧 {t}</span>
                  ))}
                </div>
              )}
            </div>
          </div>
        ))}
        {status === 'loading' && (
          <div className="bubble-row assistant">
            <div className="bubble assistant typing">
              <span className="dot" /><span className="dot" /><span className="dot" />
            </div>
          </div>
        )}
        <div ref={bottomRef} />
      </div>

      <div className="chat-suggestions">
        {SUGGESTIONS.map((s, i) => (
          <button key={i} className="suggestion" onClick={() => send(s)} disabled={status === 'loading'}>
            {s.length > 60 ? s.slice(0, 57) + '…' : s}
          </button>
        ))}
      </div>

      <div className="chat-input">
        <textarea
          rows="2"
          placeholder="Describe your HCP interaction in plain words…"
          value={input}
          onChange={(e) => setInput(e.target.value)}
          onKeyDown={(e) => {
            if (e.key === 'Enter' && !e.shiftKey) {
              e.preventDefault()
              send()
            }
          }}
        />
        <button className="btn-primary" onClick={() => send()} disabled={status === 'loading' || !input.trim()}>
          Send
        </button>
      </div>
    </div>
  )
}
