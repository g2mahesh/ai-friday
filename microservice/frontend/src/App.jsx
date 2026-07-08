import { useState, useEffect, useRef } from 'react'

export default function App() {
  const [history, setHistory] = useState([])
  const [input, setInput] = useState('')
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)
  const chatWindowRef = useRef(null)

  useEffect(() => {
    fetch('/history').then(r => r.json()).then(setHistory)
  }, [])

  useEffect(() => {
    if (chatWindowRef.current)
      chatWindowRef.current.scrollTop = chatWindowRef.current.scrollHeight
  }, [history])

  async function handleSubmit(e) {
    e.preventDefault()
    if (!input.trim()) return
    setError('')
    setLoading(true)

    const res = await fetch('/chat', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ user_input: input }),
    })
    const data = await res.json()
    setLoading(false)

    if (!res.ok) {
      setError(data.error || 'Something went wrong.')
      setHistory(h => [...h, { role: 'user', content: input, blocked: true, reason: data.error }])
    } else {
      setHistory(h => [
        ...h,
        { role: 'user', content: input, blocked: false },
        { role: 'assistant', content: data.response, tokens: data.tokens, latency_ms: data.latency_ms, rag_used: data.rag_used },
      ])
    }
    setInput('')
  }

  return (
    <>
      <header>
        <h1>⚡ GenAI Chat</h1>
        <div className="badges">
          <span className="badge guard">🛡 Guardrails</span>
          <span className="badge rag">🔍 RAG / VectorDB</span>
          <span className="badge token">🪙 Token Optimizer</span>
          <span className="badge telem">📊 Telemetry</span>
        </div>
        <a className="telem-link" href="/telemetry" target="_blank">View Telemetry →</a>
      </header>

      <div className="chat-window" ref={chatWindowRef}>
        {error && <div className="error-banner">🚫 {error}</div>}
        {history.length === 0 && <div className="empty-state">Ask anything to get started.</div>}

        {history.map((msg, i) => (
          msg.role === 'user' ? (
            <div key={i} className={`msg ${msg.blocked ? 'blocked' : 'user'}`}>
              {msg.content}
              {msg.blocked && <div className="msg-meta"><span>🚫 Blocked — {msg.reason}</span></div>}
            </div>
          ) : (
            <div key={i} className="msg assistant">
              {msg.content}
              <div className="msg-meta">
                {msg.tokens && <span>🪙 {msg.tokens} tokens</span>}
                {msg.latency_ms && <span>⏱ {msg.latency_ms}ms</span>}
                {msg.rag_used && <span className="rag-tag">🔍 RAG context used</span>}
              </div>
            </div>
          )
        ))}

        {loading && <div className="msg assistant">Thinking…</div>}
      </div>

      <div className="input-area">
        <form onSubmit={handleSubmit}>
          <textarea
            rows={2}
            placeholder="Type your message..."
            value={input}
            onChange={e => setInput(e.target.value)}
            onKeyDown={e => { if (e.key === 'Enter' && !e.shiftKey) { e.preventDefault(); handleSubmit(e) } }}
            required
          />
          <button type="submit" disabled={loading}>Send</button>
        </form>
      </div>
    </>
  )
}
