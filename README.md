# AI-First CRM — HCP Module: Log Interaction Screen

An AI-first Customer Relationship Management (CRM) module for the pharmaceutical / life-science field force. Field representatives can log their interactions with **Healthcare Professionals (HCPs)** in two ways:

1. **📋 Structured Form** — a classic CRM form (HCP, type, date, products, samples, sentiment, notes, follow-up flag). Every form submission also gets an **AI-generated summary**.
2. **💬 Conversational AI Assistant** — the rep simply *describes* the visit in natural language ("Met Dr. Asha Menon today, discussed CardioPlus, she was positive, follow up next week") and a **LangGraph agent** extracts the details, calls the right tool and writes the record to the database.

![Stack](https://img.shields.io/badge/React-Redux-blue) ![Stack](https://img.shields.io/badge/FastAPI-Python-green) ![Stack](https://img.shields.io/badge/LangGraph-Groq%20gemma2--9b--it-orange) ![Stack](https://img.shields.io/badge/PostgreSQL-DB-lightblue)

---

## Architecture

```
┌────────────────────────┐        ┌──────────────────────────────┐
│  React + Redux (Vite)  │  HTTP  │        FastAPI backend       │
│  Inter font UI         │───────▶│  /api/hcps  /api/interactions │
│  Form  ⟷  Chat toggle  │        │  /api/chat  /api/followups   │
└────────────────────────┘        └──────────────┬───────────────┘
                                                 │
                                   ┌─────────────▼──────────────┐
                                   │      LangGraph Agent       │
                                   │  Groq LLM: gemma2-9b-it    │
                                   │  (fallback: llama-3.3-70b) │
                                   │   agent ⟷ tools ReAct loop │
                                   └─────────────┬──────────────┘
                                                 │ 6 tools
                                   ┌─────────────▼──────────────┐
                                   │        PostgreSQL          │
                                   │ hcps · interactions ·      │
                                   │ follow_ups                 │
                                   └────────────────────────────┘
```

### Role of the LangGraph agent

The agent is the **conversational brain** of the Log Interaction screen. It runs a classic ReAct loop built with `StateGraph(MessagesState)`:

`START → agent (Groq LLM with tools bound) → tools_condition → tools (ToolNode) → agent → … → END`

- It understands free-text descriptions of field visits and **extracts entities** (HCP name, date, products, samples, sentiment, follow-up intent).
- It **chooses and executes tools** against the Postgres database.
- It keeps **per-session conversation memory** (LangGraph `MemorySaver` checkpointer), so multi-turn corrections work: *"actually change that sentiment to Positive"*.
- It validates before writing (e.g. checks the HCP exists, suggests close matches).

### The 6 LangGraph tools (`backend/app/agent/tools.py`)

| # | Tool | What it does |
|---|------|--------------|
| 1 | `search_hcps` | Find HCP profiles by name, specialty, hospital or city |
| 2 | **`log_interaction`** *(required)* | Captures a new interaction. The LLM extracts type, date, products, samples, sentiment and follow-up flag from the rep's message and writes the row |
| 3 | **`edit_interaction`** *(required)* | Modifies any field of an already-logged interaction by ID (partial updates supported) |
| 4 | `get_interaction_history` | Lists recent interactions (optionally per HCP) — also how the agent finds IDs before editing |
| 5 | `schedule_follow_up` | Creates a follow-up reminder (due date + note) for an HCP |
| 6 | `get_crm_stats` | Analytics: totals, breakdown by type/sentiment, pending follow-ups, most-contacted HCPs |

---

## Tech stack

| Layer | Technology |
|-------|------------|
| Frontend | React 18, Redux Toolkit, Vite, Google **Inter** font |
| Backend | Python, FastAPI, SQLAlchemy 2 |
| AI agent | **LangGraph** + **Groq** `gemma2-9b-it` (fallback `llama-3.3-70b-versatile`) |
| Database | PostgreSQL |

---

## How to run

### Prerequisites

- Python 3.11+
- Node.js 18+
- PostgreSQL running locally with an empty database (e.g. `CRM_HCP`)
- A free Groq API key → https://console.groq.com/keys

### 1. Backend

```bash
cd backend
python -m venv .venv
# Windows:
.venv\Scripts\activate
# macOS/Linux:
# source .venv/bin/activate

pip install -r requirements.txt

# configure secrets
copy .env.example .env      # (cp on macOS/Linux)
# then edit .env: set GROQ_API_KEY and your Postgres DATABASE_URL

uvicorn app.main:app --reload --port 8000
```

On first start the backend **creates all tables automatically** and seeds 5 sample HCPs. API docs: http://localhost:8000/docs

### 2. Frontend

```bash
cd frontend
npm install
npm run dev
```

Open **http://localhost:5173** — API calls are proxied to the backend on port 8000.

### Try it

- **Form mode**: pick an HCP, fill in the visit details, submit → the interaction appears on the right with an ✨ AI summary.
- **Chat mode**: type e.g.
  - `Met Dr. Asha Menon today, discussed CardioPlus. She was very positive, wants trial data. Follow up next week.` → `log_interaction` (+ often `schedule_follow_up`)
  - `Show my last 5 interactions` → `get_interaction_history`
  - `Change the sentiment of interaction 1 to Positive` → `edit_interaction`
  - `Schedule a follow-up with Dr. Rajesh Kumar tomorrow` → `schedule_follow_up`
  - `Give me my CRM stats` → `get_crm_stats`

Every assistant reply shows 🔧 chips with the exact tools the agent invoked, and the interaction list refreshes automatically whenever the agent changed data.

---

## Project structure

```
├── backend/
│   ├── requirements.txt
│   ├── .env.example
│   └── app/
│       ├── main.py               # FastAPI app, CORS, startup (create tables + seed)
│       ├── config.py             # env vars (.env)
│       ├── database.py           # SQLAlchemy engine/session
│       ├── models.py             # HCP, Interaction, FollowUp
│       ├── schemas.py            # Pydantic request/response models
│       ├── seed.py               # 5 sample HCPs
│       ├── agent/
│       │   ├── graph.py          # LangGraph ReAct agent (Groq gemma2-9b-it)
│       │   ├── tools.py          # the 6 CRM tools
│       │   └── summarizer.py     # AI summary for form-logged interactions
│       └── routers/
│           ├── hcps.py           # GET/POST /api/hcps
│           ├── interactions.py   # CRUD /api/interactions, GET /api/followups
│           └── chat.py           # POST /api/chat → LangGraph agent
└── frontend/
    └── src/
        ├── App.jsx               # layout + form/chat mode toggle
        ├── store/                # Redux Toolkit slices (hcps, interactions, chat)
        ├── api/client.js         # fetch wrapper
        └── components/
            ├── LogInteractionForm.jsx
            ├── ChatInterface.jsx
            ├── InteractionList.jsx
            └── EditInteractionModal.jsx
```

## Note on the LLM model

The assignment specifies Groq's `gemma2-9b-it`. **Groq has since decommissioned this model** (see https://console.groq.com/docs/deprecations — the API returns `model_decommissioned`). This project therefore:

- keeps `gemma2-9b-it` configured as the **primary** model (`GROQ_MODEL` in `.env`), exactly as required, and
- automatically falls back to **`llama-3.3-70b-versatile`** — the alternative model explicitly mentioned in the assignment — when the primary is unavailable. The switch is sticky, so subsequent requests go straight to the working model.

If Groq ever restores a Gemma model, no code change is needed — just update `GROQ_MODEL` in `.env`.

## Design notes

- **AI-first, not AI-only**: the chat assistant is the fastest path for reps in the field, but the structured form remains for precision — both write to the same tables and the AI summarizer enriches form entries too.
- **Safety rails**: tools validate HCP existence, whitelist interaction types/sentiments, and the agent is instructed never to invent data.
- **Resilience**: if the primary Groq model is unavailable, the backend transparently retries with `llama-3.3-70b-versatile`; form logging never fails because of the AI layer.
