import { useState } from 'react'
import { useDispatch, useSelector } from 'react-redux'
import { stopEditing, updateInteraction } from '../store/interactionsSlice'

export default function EditInteractionModal() {
  const dispatch = useDispatch()
  const editing = useSelector((s) => s.interactions.editing)
  const [form, setForm] = useState({
    interaction_type: editing.interaction_type,
    interaction_date: editing.interaction_date,
    products_discussed: editing.products_discussed,
    notes: editing.notes,
    sentiment: editing.sentiment,
    samples_provided: editing.samples_provided,
    follow_up_required: editing.follow_up_required,
  })

  const set = (field) => (e) =>
    setForm({
      ...form,
      [field]: e.target.type === 'checkbox' ? e.target.checked : e.target.value,
    })

  const save = (e) => {
    e.preventDefault()
    dispatch(updateInteraction({ id: editing.id, data: form }))
  }

  return (
    <div className="modal-backdrop" onClick={() => dispatch(stopEditing())}>
      <form className="modal" onClick={(e) => e.stopPropagation()} onSubmit={save}>
        <h3>Edit Interaction #{editing.id} — {editing.hcp?.name}</h3>
        <div className="grid-2">
          <label>
            Type
            <select value={form.interaction_type} onChange={set('interaction_type')}>
              {['Meeting', 'Call', 'Email', 'Conference', 'Virtual'].map((t) => (
                <option key={t}>{t}</option>
              ))}
            </select>
          </label>
          <label>
            Date
            <input type="date" value={form.interaction_date} onChange={set('interaction_date')} />
          </label>
          <label>
            Sentiment
            <select value={form.sentiment} onChange={set('sentiment')}>
              {['Positive', 'Neutral', 'Negative'].map((s) => (
                <option key={s}>{s}</option>
              ))}
            </select>
          </label>
          <label>
            Products Discussed
            <input value={form.products_discussed} onChange={set('products_discussed')} />
          </label>
          <label>
            Samples Provided
            <input value={form.samples_provided} onChange={set('samples_provided')} />
          </label>
        </div>
        <label>
          Notes
          <textarea rows="3" value={form.notes} onChange={set('notes')} />
        </label>
        <label className="checkbox">
          <input type="checkbox" checked={form.follow_up_required} onChange={set('follow_up_required')} />
          Follow-up required
        </label>
        <div className="form-footer">
          <button type="button" className="btn-ghost" onClick={() => dispatch(stopEditing())}>
            Cancel
          </button>
          <button type="submit" className="btn-primary">Save Changes</button>
        </div>
      </form>
    </div>
  )
}
