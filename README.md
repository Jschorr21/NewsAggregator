# NewsAggregator

AI-powered news aggregation with newsletter generation using OpenAI's Agent SDK.

## Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                          Frontend (UI)                          │
│                     React + Vite (port 3001)                    │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────────────────┐ │
│  │  SearchBar  │  │   Sidebar   │  │   StreamingOutput       │ │
│  │  (topic)    │  │ (categories)│  │   (markdown rendered)   │ │
│  └──────┬──────┘  └──────┬──────┘  └─────────────────────────┘ │
└─────────┼────────────────┼──────────────────────────────────────┘
          │                │
          ▼                ▼
    ┌─────────────────────────────────────┐
    │     /api/search   /api/newsletter   │  ◄── Vite Proxy
    └─────────────────────────────────────┘
                      │
                      ▼
┌─────────────────────────────────────────────────────────────────┐
│                   Backend (FastAPI - port 8000)                  │
│  ┌──────────────────────────────────────────────────────────┐  │
│  │                    Agent Workflow                         │  │
│  │  ┌────────────┐    ┌────────────┐    ┌────────────────┐  │  │
│  │  │ Orchestrator│───▶│ News Agent │───▶│Newsletter Agent│  │  │
│  │  │   Agent    │    │            │    │                │  │  │
│  │  └────────────┘    └─────┬──────┘    └────────────────┘  │  │
│  │                          │                                │  │
│  │                    ┌─────▼──────┐                        │  │
│  │                    │ Web Search │                        │  │
│  │                    │   Agent    │                        │  │
│  │                    └────────────┘                        │  │
│  └──────────────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────────┘
```

## Quick Start

### Prerequisites

- Python 3.10+
- Node.js 18+
- OpenAI API key

### Setup

1. **Clone and setup environment**:
   ```bash
   cd NewsAggregator
   python3 -m venv venv
   source venv/bin/activate
   pip install -r requirements.txt
   ```

2. **Set your OpenAI API key**:
   ```bash
   export OPENAI_API_KEY='your-api-key-here'
   ```

3. **Install frontend dependencies**:
   ```bash
   cd ui
   npm install
   ```

### Running the Application

**Option 1: Use the startup script (recommended)**:
```bash
./start-dev.sh
```

This starts both the backend (port 8000) and frontend (port 3001).

**Option 2: Run separately**:

Terminal 1 - Backend:
```bash
source venv/bin/activate
cd src
uvicorn api:app --reload --port 8000
```

Terminal 2 - Frontend:
```bash
cd ui
npm run dev
```

Then open http://localhost:3001 in your browser.

## Usage

1. **Search for news**: Enter a topic in the search bar (e.g., "artificial intelligence", "climate change")
2. **Generate newsletter**: Click "Generate Newsletter" in the sidebar
3. **View results**: The AI agent will stream the generated newsletter with markdown formatting

## Project Structure

```
NewsAggregator/
├── src/                    # Backend Python code
│   ├── api.py              # FastAPI endpoints (edit this for API changes)
│   ├── NA_agents/          # Agent definitions (edit these independently)
│   │   ├── orchestrator.py # Main orchestrator agent
│   │   ├── news_agent.py   # News gathering agent
│   │   ├── web_search_agent.py  # Web search tool
│   │   ├── grouping_agent.py    # Article grouping agent
│   │   └── newsletter_agent.py  # Newsletter formatting agent
│   └── news_aggregator.py  # Standalone CLI script
├── ui/                     # Frontend React app
│   ├── src/
│   │   ├── App.jsx
│   │   ├── components/
│   │   ├── hooks/
│   │   │   └── useNewsApi.js  # API integration hook
│   │   └── styles/
│   └── vite.config.js      # Proxy configuration
├── start-dev.sh            # Development startup script
├── requirements.txt        # Python dependencies
└── README.md
```

## Editing Agents Independently

The agent workflow is defined in `src/NA_agents/`. You can modify agent prompts and behavior without touching the UI:

- **`orchestrator.py`**: Controls overall workflow routing
- **`news_agent.py`**: Defines how news is gathered and searched
- **`web_search_agent.py`**: Web search tool configuration
- **`grouping_agent.py`**: Article deduplication and categorization
- **`newsletter_agent.py`**: Newsletter formatting and structure

Changes to agents are picked up automatically when the backend restarts (uvicorn `--reload` handles this).

## API Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/search` | POST | Search for news on a topic (streaming) |
| `/newsletter` | POST | Generate a newsletter (streaming) |
| `/health` | GET | Health check |

### Example Request

```bash
curl -X POST http://localhost:8000/search \
  -H "Content-Type: application/json" \
  -d '{"query": "artificial intelligence"}' \
  --no-buffer
```

## Troubleshooting

### "OPENAI_API_KEY not set"
Set your API key: `export OPENAI_API_KEY='sk-...'`

### Frontend can't connect to backend
1. Ensure backend is running on port 8000
2. Check Vite proxy in `ui/vite.config.js`

### Agent workflow loops infinitely
Check `src/api.py` - ensure agents don't have circular handoffs back to orchestrator.
