import { createSlice, createAsyncThunk } from '@reduxjs/toolkit'
import { api } from '../api/client'

// One chat session per browser load, so the agent keeps conversation memory
const SESSION_ID = `session-${Date.now()}-${Math.random().toString(36).slice(2, 8)}`

export const sendMessage = createAsyncThunk('chat/send', (message) =>
  api.sendChat(message, SESSION_ID)
)

const chatSlice = createSlice({
  name: 'chat',
  initialState: {
    messages: [
      {
        role: 'assistant',
        text: "Hi! I'm your CRM assistant. Tell me about an HCP interaction and I'll log it — e.g. \"Met Dr. Asha Menon today, discussed CardioPlus, she was positive, needs a follow-up next week.\" You can also ask me to edit a log, show history, schedule follow-ups or give stats.",
        tools: [],
      },
    ],
    status: 'idle',
    error: null,
    lastDataChange: 0, // timestamp bump -> other components refetch
  },
  reducers: {},
  extraReducers: (builder) => {
    builder
      .addCase(sendMessage.pending, (state, action) => {
        state.status = 'loading'
        state.error = null
        state.messages.push({ role: 'user', text: action.meta.arg, tools: [] })
      })
      .addCase(sendMessage.fulfilled, (state, action) => {
        state.status = 'idle'
        state.messages.push({
          role: 'assistant',
          text: action.payload.reply,
          tools: action.payload.tools_used,
        })
        if (action.payload.data_changed) state.lastDataChange = Date.now()
      })
      .addCase(sendMessage.rejected, (state, action) => {
        state.status = 'idle'
        state.error = action.error.message
        state.messages.push({
          role: 'assistant',
          text: `⚠️ Sorry, something went wrong: ${action.error.message}`,
          tools: [],
        })
      })
  },
})

export default chatSlice.reducer
