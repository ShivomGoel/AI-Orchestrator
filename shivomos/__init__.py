"""
AI Agent Orchestrator - Modular Slack Bot System

A production-ready AI Agent Orchestrator that:
- Communicates via Slack
- Routes commands to specific agents
- Supports periodic proactive messages
- Is easily extensible

Quick Start:
    1. Copy .env.example to .env and configure
    2. Run: python -m shivomos.main
    3. Configure Slack app with event subscriptions
"""

__version__ = "1.0.0"
__author__ = "AI Orchestrator Team"

from .config import get_settings
from .orchestrator import get_orchestrator
from .agent_registry import get_registry
from .scheduler import get_scheduler
from .database import get_database

__all__ = [
    "get_settings",
    "get_orchestrator",
    "get_registry",
    "get_scheduler",
    "get_database",
]
