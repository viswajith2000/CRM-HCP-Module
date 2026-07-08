import { createSlice, createAsyncThunk } from '@reduxjs/toolkit'
import { api } from '../api/client'

export const fetchInteractions = createAsyncThunk('interactions/fetch', () =>
  api.getInteractions()
)
export const createInteraction = createAsyncThunk('interactions/create', (data) =>
  api.createInteraction(data)
)
export const updateInteraction = createAsyncThunk('interactions/update', ({ id, data }) =>
  api.updateInteraction(id, data)
)
export const deleteInteraction = createAsyncThunk('interactions/delete', async (id) => {
  await api.deleteInteraction(id)
  return id
})
export const fetchFollowUps = createAsyncThunk('followups/fetch', () => api.getFollowUps())

const interactionsSlice = createSlice({
  name: 'interactions',
  initialState: {
    items: [],
    followUps: [],
    status: 'idle',
    saveStatus: 'idle',
    error: null,
    editing: null, // interaction being edited in the modal
  },
  reducers: {
    startEditing(state, action) {
      state.editing = action.payload
    },
    stopEditing(state) {
      state.editing = null
    },
    resetSaveStatus(state) {
      state.saveStatus = 'idle'
      state.error = null
    },
  },
  extraReducers: (builder) => {
    builder
      .addCase(fetchInteractions.fulfilled, (state, action) => {
        state.status = 'succeeded'
        state.items = action.payload
      })
      .addCase(createInteraction.pending, (state) => {
        state.saveStatus = 'saving'
        state.error = null
      })
      .addCase(createInteraction.fulfilled, (state, action) => {
        state.saveStatus = 'saved'
        state.items.unshift(action.payload)
      })
      .addCase(createInteraction.rejected, (state, action) => {
        state.saveStatus = 'failed'
        state.error = action.error.message
      })
      .addCase(updateInteraction.fulfilled, (state, action) => {
        const idx = state.items.findIndex((i) => i.id === action.payload.id)
        if (idx !== -1) state.items[idx] = action.payload
        state.editing = null
      })
      .addCase(deleteInteraction.fulfilled, (state, action) => {
        state.items = state.items.filter((i) => i.id !== action.payload)
      })
      .addCase(fetchFollowUps.fulfilled, (state, action) => {
        state.followUps = action.payload
      })
  },
})

export const { startEditing, stopEditing, resetSaveStatus } = interactionsSlice.actions
export default interactionsSlice.reducer
