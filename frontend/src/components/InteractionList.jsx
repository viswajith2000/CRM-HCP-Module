import { useDispatch, useSelector } from 'react-redux'
import { deleteInteraction, startEditing } from '../store/interactionsSlice'

const SENTIMENT_CLASS = { Positive: 'ok', Neutral: 'mid', Negative: 'err' }

export default function InteractionList() {
  const dispatch = useDispatch()
  const { items, followUps } = useSelector((s) => s.interactions)
  const pendingFollowUps = followUps.filter((f) => f.status === 'pending')

  return (
    <div className="interaction-list">
      <h2>Recent Interactions <span className="count">{items.length}</span></h2>

      {items.length === 0 && (
        <p className="muted empty">No interactions yet — log your first one on the left.</p>
      )}

      <div className="cards">
        {items.map((i) => (
          <article key={i.id} className="card">
            <div className="card-top">
              <div>
                <strong>{i.hcp?.name}</strong>
                <span className="muted"> · {i.hcp?.specialty}</span>
              </div>
              <span className={`pill ${SENTIMENT_CLASS[i.sentiment] || 'mid'}`}>{i.sentiment}</span>
            </div>
            <div className="card-meta">
              <span>#{i.id}</span>
              <span>{i.interaction_type}</span>
              <span>{i.interaction_date}</span>
              <span className={`via ${i.logged_via}`}>{i.logged_via === 'chat' ? '💬 via AI chat' : '📋 via form'}</span>
            </div>
            {i.products_discussed && (
              <p className="card-line"><b>Products:</b> {i.products_discussed}</p>
            )}
            {i.samples_provided && (
              <p className="card-line"><b>Samples:</b> {i.samples_provided}</p>
            )}
            {i.notes && <p className="card-line notes">{i.notes}</p>}
            {i.summary && <p className="ai-summary">✨ {i.summary}</p>}
            <div className="card-actions">
              {i.follow_up_required && <span className="pill warn">Follow-up needed</span>}
              <span className="spacer" />
              <button className="btn-ghost" onClick={() => dispatch(startEditing(i))}>Edit</button>
              <button
                className="btn-ghost danger"
                onClick={() => {
                  if (window.confirm(`Delete interaction #${i.id}?`)) {
                    dispatch(deleteInteraction(i.id))
                  }
                }}
              >
                Delete
              </button>
            </div>
          </article>
        ))}
      </div>

      <h2 className="followups-title">
        Pending Follow-ups <span className="count">{pendingFollowUps.length}</span>
      </h2>
      {pendingFollowUps.length === 0 && <p className="muted empty">No pending follow-ups.</p>}
      <div className="cards">
        {pendingFollowUps.map((f) => (
          <article key={f.id} className="card followup">
            <div className="card-top">
              <strong>{f.hcp?.name}</strong>
              <span className="pill warn">{f.due_date}</span>
            </div>
            {f.note && <p className="card-line">{f.note}</p>}
          </article>
        ))}
      </div>
    </div>
  )
}
