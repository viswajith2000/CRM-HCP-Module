import { useEffect, useState } from 'react'
import { useDispatch, useSelector } from 'react-redux'
import { createInteraction, resetSaveStatus } from '../store/interactionsSlice'

const TODAY = new Date().toISOString().slice(0, 10)

const EMPTY = {
  hcp_id: '',
  interaction_type: 'Meeting',
  interaction_date: TODAY,
  products_discussed: '',
  notes: '',
  sentiment: 'Neutral',
  samples_provided: '',
  follow_up_required: false,
}

export default function LogInteractionForm() {
  const dispatch = useDispatch()
  const hcps = useSelector((s) => s.hcps.items)
  const { saveStatus, error } = useSelector((s) => s.interactions)
  const [form, setForm] = useState(EMPTY)

  useEffect(() => () => dispatch(resetSaveStatus()), [dispatch])

  const set = (field) => (e) =>
    setForm({
      ...form,
      [field]: e.target.type === 'checkbox' ? e.target.checked : e.target.value,
    })

  const submit = (e) => {
    e.preventDefault()
    dispatch(
      createInteraction({ ...form, hcp_id: Number(form.hcp_id), logged_via: 'form' })
    ).then((action) => {
      if (action.meta.requestStatus === 'fulfilled') setForm(EMPTY)
    })
  }

  return (
    <form className="log-form" onSubmit={submit}>
      <div className="grid-2">
        <label>
          Healthcare Professional *
          <select value={form.hcp_id} onChange={set('hcp_id')} required>
            <option value="">Select an HCP…</option>
            {hcps.map((h) => (
              <option key={h.id} value={h.id}>
                {h.name} — {h.specialty}
              </option>
            ))}
          </select>
        </label>
        <label>
          Interaction Type
          <select value={form.interaction_type} onChange={set('interaction_type')}>
            {['Meeting', 'Call', 'Email', 'Conference', 'Virtual'].map((t) => (
              <option key={t}>{t}</option>
            ))}
          </select>
        </label>
        <label>
          Date
          <input type="date" value={form.interaction_date} onChange={set('interaction_date')} max={TODAY} />
        </label>
        <label>
          HCP Sentiment
          <select value={form.sentiment} onChange={set('sentiment')}>
            {['Positive', 'Neutral', 'Negative'].map((s) => (
              <option key={s}>{s}</option>
            ))}
          </select>
        </label>
        <label>
          Products Discussed
          <input
            placeholder="e.g. CardioPlus, GlucoCare"
            value={form.products_discussed}
            onChange={set('products_discussed')}
          />
        </label>
        <label>
          Samples Provided
          <input
            placeholder="e.g. CardioPlus 10mg x 5"
            value={form.samples_provided}
            onChange={set('samples_provided')}
          />
        </label>
      </div>
      <label>
        Notes
        <textarea
          rows="4"
          placeholder="What was discussed, objections raised, next steps…"
          value={form.notes}
          onChange={set('notes')}
        />
      </label>
      <label className="checkbox">
        <input type="checkbox" checked={form.follow_up_required} onChange={set('follow_up_required')} />
        Follow-up required
      </label>

      <div className="form-footer">
        <button className="btn-primary" type="submit" disabled={saveStatus === 'saving'}>
          {saveStatus === 'saving' ? 'Saving + AI summarising…' : 'Log Interaction'}
        </button>
        {saveStatus === 'saved' && <span className="status ok">✓ Interaction logged with AI summary</span>}
        {saveStatus === 'failed' && <span className="status err">✗ {error}</span>}
      </div>
    </form>
  )
}
