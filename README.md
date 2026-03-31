# Novelty — AI Project Assistant

An AI-powered project assistant where users can chat with Claude, generate images, and organize project knowledge using AI agents.

## Tech Stack

- **Python + FastAPI** — API server
- **Claude API** — Chat with tool use, memory, background agent
- **Gemini API** — Image analysis
- **Supabase** — PostgreSQL database

## Features

| Feature | Description |
|---------|-------------|
| **Chat** | Conversational AI with Claude, stored per project |
| **Tools** | Claude can save/search memory, generate images, analyze images |
| **Projects & Briefs** | CRUD for projects with structured briefs |
| **Image Generation** | Generate images from chat (Stability AI or mock fallback) |
| **Image Analysis** | Analyze images using Gemini vision |
| **Memory** | Per-project knowledge persistence across conversations |
| **Background Agent** | Organizes all project data into structured memory |

## Setup

### 1. Install dependencies

```bash
cd novelty
pip install -r requirements.txt
```

### 2. Configure environment

```bash
cp .env.example .env
# Edit .env with your keys
```

Required keys:
- `SUPABASE_URL` / `SUPABASE_KEY` — from your Supabase project settings
- `ANTHROPIC_API_KEY` — from console.anthropic.com
- `GEMINI_API_KEY` — from Google AI Studio (optional, falls back to mock)
- `IMAGE_API_KEY` — Stability AI key (optional, falls back to mock)

### 3. Create database tables

Run `schema.sql` in your Supabase SQL Editor (Dashboard → SQL Editor → New Query → paste & run).

### 4. Run the server

```bash
uvicorn app.main:app --reload
```

API docs at: http://localhost:8000/docs

## API Endpoints

### Projects
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/projects/` | List all projects |
| POST | `/api/projects/` | Create a project |
| GET | `/api/projects/{id}` | Get a project |
| PATCH | `/api/projects/{id}` | Update a project |
| DELETE | `/api/projects/{id}` | Delete a project |

### Briefs
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/projects/{id}/brief` | Get project brief |
| POST | `/api/projects/{id}/brief` | Create project brief |
| PATCH | `/api/projects/{id}/brief` | Update project brief |

### Chat
| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/chat/{project_id}` | Send a message (creates conversation if needed) |
| GET | `/api/chat/{project_id}/conversations/{conv_id}/messages` | Get conversation messages |

### Conversations
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/projects/{id}/conversations` | List conversations |
| POST | `/api/projects/{id}/conversations` | Create a conversation |

### Images
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/images/{project_id}` | List project images |
| POST | `/api/images/{project_id}/generate` | Generate an image |
| POST | `/api/images/analyze` | Analyze an image with Gemini |

### Memory
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/memory/{project_id}` | List project memories |
| GET | `/api/memory/{project_id}/search?q=keyword` | Search memories |
| POST | `/api/memory/{project_id}` | Create/upsert a memory |
| DELETE | `/api/memory/{project_id}/{memory_id}` | Delete a memory |

### Background Agent
| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/agents/{project_id}/organize` | Trigger the organize agent |
| GET | `/api/agents/jobs/{job_id}` | Poll job status |
| GET | `/api/agents/{project_id}/jobs` | List all jobs for a project |

## Architecture

```
app/
├── main.py              # FastAPI app with router registration
├── config.py            # Environment variable loading
├── database.py          # Supabase client
├── models.py            # Pydantic request/response models
├── routers/
│   ├── projects.py      # Projects & briefs & conversations CRUD
│   ├── chat.py          # Chat endpoint (Claude + tools)
│   ├── images.py        # Image generation & analysis
│   ├── memory.py        # Memory CRUD & search
│   └── agents.py        # Background agent trigger & polling
└── services/
    ├── chat_service.py   # Claude chat with tool-use loop
    ├── memory_service.py # Memory read/write operations
    ├── image_service.py  # Image generation (mock/Stability) + Gemini analysis
    └── agent_service.py  # Background agent that organizes project knowledge
```

## How It Works

### Chat with Tools
When a user sends a message, Claude receives:
1. Project memory context (preloaded in system prompt)
2. Conversation history
3. Access to 5 tools: `save_memory`, `search_memory`, `get_memory_by_category`, `generate_image`, `analyze_image`

Claude checks memory before responding and saves new knowledge automatically.

### Background Agent
The organize agent (`POST /api/agents/{project_id}/organize`):
1. Gathers ALL project data (brief, conversations, images, existing memory)
2. Sends it to Claude with instructions to extract structured knowledge
3. Saves extracted memories categorized as goals, decisions, requirements, etc.
4. Runs in a background thread; poll `GET /api/agents/jobs/{job_id}` for status

### Memory Scoping
All memory is scoped per project via `project_id`. The chat system prompt includes a formatted dump of all project memories so Claude always has context.

## Example Usage

```bash
# 1. Create a project
curl -X POST http://localhost:8000/api/projects/ \
  -H "Content-Type: application/json" \
  -d '{"name": "Mobile App", "description": "A fitness tracking mobile app"}'

# 2. Add a brief (use project_id from step 1)
curl -X POST http://localhost:8000/api/projects/{project_id}/brief \
  -H "Content-Type: application/json" \
  -d '{"title": "Fitness Tracker MVP", "goals": ["Track workouts", "Social features"], "target_audience": "Fitness enthusiasts"}'

# 3. Chat about the project
curl -X POST http://localhost:8000/api/chat/{project_id} \
  -H "Content-Type: application/json" \
  -d '{"message": "What tech stack should we use for this fitness app?"}'

# 4. Generate an image
curl -X POST http://localhost:8000/api/images/{project_id}/generate \
  -H "Content-Type: application/json" \
  -d '{"prompt": "Modern fitness tracking app UI mockup, clean design"}'

# 5. Trigger the background agent to organize knowledge
curl -X POST http://localhost:8000/api/agents/{project_id}/organize

# 6. Poll job status
curl http://localhost:8000/api/agents/jobs/{job_id}
```
