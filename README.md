# AI Agent Orchestrator

A production-ready, modular AI Agent system with Slack integration.

## Overview

The AI Agent Orchestrator is a backend system that:
- Communicates via Slack (bot integration)
- Routes commands like `/dsa status` to specific agents
- Each agent handles its own logic independently
- Supports periodic proactive messages based on a scheduler
- Is easily extensible (adding Agent #9 requires minimal changes)

## Architecture

```
shivomos/
├── main.py              # FastAPI server & Slack integration
├── orchestrator.py      # Message routing & agent coordination
├── agent_registry.py    # Central agent registration
├── scheduler.py        # APScheduler for periodic tasks
├── config.py           # Environment configuration
├── database.py         # SQLite async database layer
├── agents/
│   ├── base_agent.py   # Abstract base class for agents
│   ├── dsa_agent.py    # DSA (Algorithms) assistant
│   ├── gym_agent.py    # Fitness tracking agent
│   └── email_agent.py  # Email management agent
└── llm/
    └── client.py       # Pluggable LLM layer
```

## Quick Start

### 1. Prerequisites

- Python 3.11+
- Slack workspace with admin access to create apps

### 2. Installation

```bash
# Clone the repository
cd AI-Orchestrator

# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Copy environment file
cp .env.example .env
```

### 3. Slack App Setup

1. Go to [Slack API](https://api.slack.com/apps)
2. Create a new app (From scratch)
3. Add the following OAuth scopes:
   - `chat:write`
   - `channels:read`
   - `groups:read`
4. Enable Events API:
   - Subscribe to `message.channels` events
   - Subscribe to `message.groups` events
5. Enable Interactive Components (for slash commands)
6. Install app to workspace
7. Copy Bot User OAuth Token to `.env`
8. Copy Signing Secret to `.env`

### 4. Configuration

Edit `.env` file:

```env
SLACK_BOT_TOKEN=xoxb-your-token
SLACK_SIGNING_SECRET=your-secret
DEBUG=false
LOG_LEVEL=INFO
```

### 5. Run the Server

```bash
# Development
python -m shivomos.main

# Or with uvicorn
uvicorn shivomos.main:app --reload --port 8000
```

### 6. Docker Deployment

```bash
# Build and run
docker-compose up -d

# Development mode
docker-compose --profile dev up
```

## Usage

### Available Commands

```
/help                    - Show all available agents
/dsa status              - Check DSA practice stats
/dsa explain binary-search - Learn about algorithms
/gym log bench-press    - Log a workout
/gym workout            - Get today's workout
/email draft meeting    - Generate email draft
/email followup          - Check pending follow-ups
```

### Sample Agents

1. **DSA Agent** (`/dsa`)
   - Algorithm explanations
   - Time complexity analysis
   - Practice problems

2. **Gym Agent** (`/gym`)
   - Workout logging
   - Exercise suggestions
   - Progress tracking

3. **Email Agent** (`/email`)
   - Draft generation
   - Follow-up reminders
   - Template library

## Adding Agent #9

To add a new agent (e.g., Weather Agent):

### Step 1: Create Agent File

```python
# agents/weather_agent.py
from .base_agent import BaseAgent

class WeatherAgent(BaseAgent):
    def __init__(self):
        super().__init__("weather", "Weather updates")
    
    def handle_message(self, message: str) -> str:
        if "forecast" in message.lower():
            return "Weather: Sunny, 72°F"
        return "Please ask about forecast"
    
    def periodic_check(self) -> str:
        # Optional: send alerts
        return None
```

### Step 2: Export in agents/__init__.py

```python
from .weather_agent import WeatherAgent
__all__ = [..., "WeatherAgent"]
```

### Step 3: Register in agent_registry.py

```python
from .agents.weather_agent import WeatherAgent
registry.register(WeatherAgent())
```

That's it! The orchestrator will automatically route `/weather` commands.

## API Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/` | GET | Service info |
| `/health` | GET | Health check |
| `/slack/events` | POST | Slack Events API |
| `/slack/commands` | POST | Slack Slash Commands |
| `/agents` | GET | List all agents |
| `/agents/{name}/logs` | GET | Get agent logs |
| `/scheduler/trigger` | POST | Manual trigger |

## Production Considerations

1. **SSL/TLS**: Use a reverse proxy (nginx, traefik) for HTTPS
2. **Database**: Use PostgreSQL for production:
   ```env
   DATABASE_URL=postgresql+asyncpg://user:pass@db:5432/orchestrator
   ```
3. **Secrets**: Use Docker secrets or a secrets manager
4. **Logging**: Set up log aggregation (ELK, CloudWatch)
5. **Monitoring**: Add metrics (Prometheus, Datadog)

## Development

```bash
# Run tests
pytest

# Run with coverage
pytest --cov=shivomos

# Type checking
mypy shivomos/

# Format code
black shivomos/
isort shivomos/
```

## License

MIT License - See LICENSE file for details

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Run tests
5. Submit a pull request
