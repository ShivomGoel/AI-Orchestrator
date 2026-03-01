"""
Configuration module for AI Agent Orchestrator.
Handles environment variables and settings with validation.
"""

import os
import logging
from typing import Optional
from pydantic import BaseModel, Field
from pydantic_settings import BaseSettings


# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger("shivomos")


class Settings(BaseSettings):
    """
    Application settings loaded from environment variables.
    All sensitive values should be set via environment variables, not hardcoded.
    """
    
    model_config = {
        "env_file": ".env",
        "env_file_encoding": "utf-8",
        "case_sensitive": False,
        "extra": "ignore"
    }
    
    # Slack Configuration
    slack_bot_token: str = Field(
        default="",
        description="Slack Bot User OAuth Token (xoxb-...)"
    )
    slack_signing_secret: str = Field(
        default="",
        description="Slack Signing Secret for event verification"
    )
    slack_app_token: str = Field(
        default="",
        description="Slack App Level Token (xapp-...) for Socket Mode"
    )
    
    # Server Configuration
    host: str = Field(
        default="0.0.0.0",
        description="Host to bind the server to"
    )
    port: int = Field(
        default=8000,
        description="Port to bind the server to"
    )
    
    # Database Configuration
    database_url: str = Field(
        default="sqlite+aiosqlite:///./data/orchestrator.db",
        description="Database connection URL"
    )
    
    # Scheduler Configuration
    scheduler_interval_seconds: int = Field(
        default=60,
        description="Interval in seconds for running periodic agent checks"
    )
    
    # LLM Configuration
    llm_provider: str = Field(
        default="mock",
        description="LLM provider: openai, anthropic, mock"
    )
    openai_api_key: Optional[str] = Field(
        default=None,
        description="OpenAI API Key"
    )
    anthropic_api_key: Optional[str] = Field(
        default=None,
        description="Anthropic API Key"
    )
    anthropic_model: str = Field(
        default="claude-3-sonnet-20240229",
        description="Anthropic model to use"
    )
    openai_model: str = Field(
        default="gpt-4-turbo-preview",
        description="OpenAI model to use"
    )
    
    # Agent Configuration
    agent_status_command: str = Field(
        default="status",
        description="Default status command for all agents"
    )
    
    # Logging Configuration
    log_level: str = Field(
        default="INFO",
        description="Logging level: DEBUG, INFO, WARNING, ERROR, CRITICAL"
    )
    log_file: Optional[str] = Field(
        default=None,
        description="Optional log file path"
    )
    
    # Development flags
    debug: bool = Field(
        default=False,
        description="Enable debug mode"
    )


# Global settings instance
_settings: Optional[Settings] = None


def get_settings() -> Settings:
    """
    Get the application settings instance.
    
    Returns:
        Settings: Application settings singleton
    """
    global _settings
    if _settings is None:
        _settings = Settings()
    return _settings


def validate_slack_config() -> bool:
    """
    Validate that Slack configuration is present.
    
    Returns:
        bool: True if Slack is properly configured
    """
    settings = get_settings()
    return bool(settings.slack_bot_token and settings.slack_signing_secret)
