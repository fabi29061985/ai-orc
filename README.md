# AI Orc - Hierarchical AI Process Automation Framework

A modular automation framework that orchestrates business processes using hierarchically organized AI agents, mirroring real enterprise structures:

- **Organization Level** (Strategic): Interprets goals, develops strategy, defines KPIs
- **Department Level** (Tactical): Analyzes sub-tasks, selects models, schedules execution
- **Task Level** (Operative): Executes concrete processes, API interactions, data processing

## Tech Stack

| Layer | Technology |
|-------|-----------|
| Backend | Python 3.12+, FastAPI, CrewAI, SQLAlchemy 2.0 |
| LLM Router | Custom Python, Anthropic/OpenAI/Ollama |
| Frontend | Next.js 14+, React 18, TypeScript, Tailwind CSS |
| Database | PostgreSQL 16, Redis 7 |
| Messaging | RabbitMQ 3.13 |
| Deployment | Docker, Kubernetes |

## Quick Start

### 1. Start Infrastructure

```bash
cd infra/docker
docker compose up -d
```

### 2. Backend Setup

```bash
cd backend
pip install -e ".[dev]"
cp .env.example .env  # Edit with your API keys
alembic upgrade head
uvicorn ai_orc.main:app --reload
```

### 3. Frontend Setup

```bash
cd frontend
npm install
npm run dev
```

## Project Structure

```
ai-orc/
├── backend/           # Python FastAPI + CrewAI
│   ├── src/ai_orc/
│   │   ├── api/       # REST API routes
│   │   ├── core/      # Agent hierarchy (Org/Dept/Task)
│   │   ├── router/    # Custom LLM router
│   │   ├── events/    # RabbitMQ event system
│   │   ├── models/    # SQLAlchemy ORM
│   │   └── services/  # Business logic
│   └── tests/
├── frontend/          # Next.js dashboard
├── infra/
│   ├── docker/        # Docker Compose (dev)
│   └── k8s/           # Kubernetes manifests
└── README.md
```

## Architecture

```
User / API
   ↓
Organization Agent (CrewAI) → Strategy Engine
   ↓
Department Agent(s) (CrewAI) → Task Planner + LLM Router
   ↓
Task Agents (CrewAI) → External APIs / Systems
   ↑
Reporting & Feedback Loop
```

## License

Proprietary - All rights reserved.
