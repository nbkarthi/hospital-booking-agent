# SlotFix

AI-powered appointment management system that reduces no-shows and automatically fills empty slots for clinics.

**Nemo** is the built-in demo chatbot on the login page — a virtual assistant that helps patients book, reschedule, or cancel appointments without logging in.

---

## Prerequisites

- Python 3.11+
- [uv](https://docs.astral.sh/uv/) package manager
- A [DeepSeek API key](https://platform.deepseek.com/) (for Nemo)

## Quick Start

```bash
# 1. Install dependencies
uv sync

# 2. Create your .env file
cp .env.example .env
```

Edit `.env` and add your keys:

```env
DATABASE_URL=sqlite:///./slotfix.db
JWT_SECRET=slotfix-jwt-secret-change-me-in-production
JWT_ALGORITHM=HS256
JWT_EXPIRY_HOURS=8
DEEPSEEK_API_KEY=sk-...        # Required for Nemo
OPENAI_API_KEY=sk-...           # Optional — for the main WhatsApp agent
```

```bash
# 3. Run migrations
uv run alembic upgrade head

# 4. Seed the database with demo data
uv run python seed.py

# 5. Start the server
uv run uvicorn main:app --reload  
```

The app is now running at **http://localhost:8000**.

## Using Nemo

Nemo lives on the login page at `/login`. Open the chat widget in the bottom-right corner and start a conversation.

### What Nemo can do

- Book a new appointment
- Look up existing appointments
- Reschedule or cancel bookings
- Create new patient profiles

### API endpoint

```
POST /nemo/chat
```

```json
{
  "session_id": "any-unique-string",
  "message": "Hi, I'd like to book an appointment"
}
```

Response:

```json
{
  "reply": "Welcome! I can help you book an appointment...",
  "state": "MAIN_MENU",
  "visitor": null
}
```

### Health check

```
GET /nemo/health
```

## Demo Credentials

After running `seed.py`:

| Email | Password | Role |
|-------|----------|------|
| admin@slotfix.ai | password | Admin |
| business@slotfix.ai | password | Business |
| clinic@slotfix.ai | password | Clinic |

## Key URLs

| URL | Description |
|-----|-------------|
| `/login` | Login page (Nemo chat widget is here) |
| `/ui/dashboard` | Slot management dashboard |
| `/ui/staff` | Staff & holiday management |
| `/ui/customers` | Patient list |
| `/ui/whatsapp` | WhatsApp simulator |
| `/docs` | Swagger API docs |
| `/nemo/health` | Nemo health check |

## Deployment (Railway)

The project is pre-configured for Railway. Connect your repo and set environment variables in the Railway dashboard. Migrations and seeding run automatically on deploy.

## Tech Stack

- **Backend:** FastAPI, SQLAlchemy, Alembic
- **Database:** SQLite (dev) / PostgreSQL (prod)
- **AI:** Strands Agents + DeepSeek (Nemo) / OpenAI (WhatsApp agent)
- **Auth:** JWT + bcrypt
- **Scheduler:** APScheduler
- **Observability:** Langfuse (optional)
