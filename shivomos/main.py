"""
Main entry point for AI Agent Orchestrator.
FastAPI server with Slack integration.
"""

import os
import json
import asyncio
import logging
from typing import Optional, Dict, Any
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request, Response, HTTPException, status
from fastapi.responses import JSONResponse
import httpx
from slack_sdk import WebClient
from slack_sdk.errors import SlackApiError
from slack_sdk.signature import SignatureVerifier

from .config import get_settings, validate_slack_config
from .database import get_database, close_database
from .orchestrator import get_orchestrator
from .scheduler import start_scheduler, get_scheduler
from .agent_registry import get_registry


# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger("shivomos")


# Global state
_slack_client: Optional[WebClient] = None
_app: Optional[FastAPI] = None


def get_slack_client() -> WebClient:
    """
    Get or create Slack WebClient.
    
    Returns:
        WebClient: Configured Slack client
    """
    global _slack_client
    
    if _slack_client is None:
        settings = get_settings()
        if not settings.slack_bot_token:
            raise ValueError("Slack bot token not configured")
        
        _slack_client = WebClient(token=settings.slack_bot_token)
    
    return _slack_client


async def send_slack_message(channel: str, text: str) -> bool:
    """
    Send a message to Slack channel.
    
    Args:
        channel: Channel ID or name (e.g., #general)
        text: Message text to send
        
    Returns:
        bool: True if message sent successfully
    """
    try:
        client = get_slack_client()
        
        # Ensure channel starts with # for channel names
        if not channel.startswith("#") and not channel.startswith("C"):
            channel = f"#{channel}"
        
        response = client.chat_postMessage(
            channel=channel,
            text=text,
            unfurl_links=False
        )
        
        return response["ok"]
        
    except SlackApiError as e:
        logger.error(f"Slack API error: {e.response['error']}")
        return False
    except Exception as e:
        logger.error(f"Error sending Slack message: {e}")
        return False


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Application lifespan manager.
    Handles startup and shutdown tasks.
    """
    settings = get_settings()
    
    # Startup
    logger.info("Starting AI Agent Orchestrator...")
    
    # Validate Slack configuration
    if not validate_slack_config():
        logger.warning(
            "Slack configuration incomplete. "
            "Set SLACK_BOT_TOKEN and SLACK_SIGNING_SECRET."
        )
    
    # Initialize database
    try:
        await get_database()
        logger.info("Database connected")
    except Exception as e:
        logger.error(f"Database connection failed: {e}")
    
    # Initialize registry (loads agents)
    registry = get_registry()
    logger.info(f"Loaded {len(registry.list_agents())} agents")
    
    # Initialize orchestrator
    orchestrator = get_orchestrator()
    logger.info("Orchestrator initialized")
    
    # Start scheduler
    try:
        await start_scheduler(slack_sender=send_slack_message)
        logger.info("Scheduler started")
    except Exception as e:
        logger.error(f"Failed to start scheduler: {e}")
    
    logger.info("AI Agent Orchestrator started successfully")
    
    yield
    
    # Shutdown
    logger.info("Shutting down AI Agent Orchestrator...")
    
    # Stop scheduler
    scheduler = get_scheduler()
    if scheduler.is_running:
        await scheduler.stop()
    
    # Close database
    await close_database()
    
    logger.info("Shutdown complete")


# Create FastAPI app
app = FastAPI(
    title="AI Agent Orchestrator",
    description="Modular AI Agent system with Slack integration",
    version="1.0.0",
    lifespan=lifespan
)


def verify_slack_request(request: Request) -> bool:
    """
    Verify that a request came from Slack.
    
    Args:
        request: FastAPI request
        
    Returns:
        bool: True if request is verified
    """
    settings = get_settings()
    signature = request.headers.get("X-Slack-Signature", "")
    timestamp = request.headers.get("X-Slack-Request-Timestamp", "")
    
    if not signature or not timestamp:
        return False
    
    # Check timestamp to prevent replay attacks
    import time
    if abs(time.time() - int(timestamp)) > 60 * 5:  # 5 minutes
        return False
    
    # Verify signature
    verifier = SignatureVerifier(settings.slack_signing_secret)
    return verifier.is_valid_request(
        body=request.body,
        timestamp=timestamp,
        signature=signature
    )


@app.get("/")
async def root():
    """Root endpoint."""
    return {
        "name": "AI Agent Orchestrator",
        "version": "1.0.0",
        "status": "running"
    }


@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {
        "status": "healthy",
        "database": "connected",
        "scheduler": "running" if get_scheduler().is_running else "stopped"
    }


@app.post("/slack/events")
async def slack_events(request: Request):
    """
    Slack Events API endpoint.
    
    Handles:
    - URL verification challenge
    - Message events
    """
    logger = logging.getLogger("shivomos.slack_events")
    
    # Get raw body for verification
    body = await request.body()
    body_text = body.decode("utf-8")
    
    # Verify request is from Slack (skip for development)
    settings = get_settings()
    if settings.debug:
        # In debug mode, skip verification
        logger.debug("Debug mode: skipping Slack verification")
    else:
        if not verify_slack_request(request):
            logger.warning("Invalid Slack request signature")
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid request"
            )
    
    # Parse JSON
    try:
        data = json.loads(body_text)
    except json.JSONDecodeError:
        logger.error("Failed to parse Slack event JSON")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid JSON"
        )
    
    # Handle URL verification
    if data.get("type") == "url_verification":
        logger.info("Slack URL verification challenge")
        return {"challenge": data.get("challenge")}
    
    # Handle event callbacks
    if data.get("type") == "event_callback":
        event = data.get("event", {})
        event_type = event.get("type")
        
        # Only handle message events
        if event_type != "message":
            logger.debug(f"Ignoring event type: {event_type}")
            return {"ok": True}
        
        # Ignore bot messages
        if event.get("bot_id"):
            logger.debug("Ignoring bot message")
            return {"ok": True}
        
        # Ignore messages without text
        message_text = event.get("text", "")
        if not message_text:
            return {"ok": True}
        
        # Get user and channel
        user_id = event.get("user")
        channel_id = event.get("channel")
        
        logger.info(
            f"Received message from {user_id} in {channel_id}"
        )
        
        # Process message through orchestrator
        try:
            orchestrator = get_orchestrator()
            response, resp_channel = await orchestrator.handle_message(
                message=message_text,
                user_id=user_id,
                channel_id=channel_id
            )
            
            # Send response to Slack
            if response:
                # Check if it's a help command
                if message_text.strip().lower() == "/help":
                    response = orchestrator.get_help()
                
                await send_slack_message(
                    channel=resp_channel or channel_id,
                    text=response
                )
                logger.info("Response sent to Slack")
            else:
                logger.debug("No response generated")
                
        except Exception as e:
            logger.error(f"Error processing message: {e}")
            # Send error message to user
            await send_slack_message(
                channel=channel_id,
                text="⚠️ An error occurred. Please try again."
            )
    
    return {"ok": True}


@app.post("/slack/commands")
async def slack_commands(request: Request):
    """
    Slack Slash Commands endpoint.
    
    Alternative endpoint for slash commands.
    Currently routes through events API.
    """
    # Parse form data
    form_data = await request.form()
    
    command = form_data.get("command", "")
    text = form_data.get("text", "")
    user_id = form_data.get("user_id", "")
    channel_id = form_data.get("channel_id", "")
    
    logger = logging.getLogger("shivomos.slack_commands")
    logger.info(f"Received command: {command} {text}")
    
    # Process through orchestrator
    try:
        orchestrator = get_orchestrator()
        
        # Handle /help specially
        if command == "/help":
            response_text = orchestrator.get_help()
        else:
            # Build full message
            full_message = f"{command} {text}"
            response_text, _ = await orchestrator.handle_message(
                message=full_message,
                user_id=user_id,
                channel_id=channel_id
            )
        
        if not response_text:
            response_text = "Command processed. (No response)"
        
        # Return as immediate response
        return Response(
            content=json.dumps({"text": response_text}),
            media_type="application/json"
        )
        
    except Exception as e:
        logger.error(f"Error processing command: {e}")
        return Response(
            content=json.dumps({
                "text": "⚠️ An error occurred while processing your command."
            }),
            media_type="application/json"
        )


@app.get("/agents")
async def list_agents():
    """List all registered agents."""
    registry = get_registry()
    return {
        "agents": registry.list_agents()
    }


@app.get("/agents/{agent_name}/logs")
async def get_agent_logs(agent_name: str, limit: int = 100):
    """Get logs for a specific agent."""
    db = await get_database()
    logs = await db.get_agent_logs(agent_name=agent_name, limit=limit)
    return {
        "agent": agent_name,
        "logs": logs
    }


@app.post("/scheduler/trigger")
async def trigger_scheduler():
    """Manually trigger the scheduler (for testing)."""
    scheduler = get_scheduler()
    messages = await scheduler.trigger_now()
    return {
        "status": "triggered",
        "messages": messages
    }


def main():
    """
    Run the application.
    """
    import uvicorn
    
    settings = get_settings()
    
    uvicorn.run(
        "shivomos.main:app",
        host=settings.host,
        port=settings.port,
        reload=settings.debug,
        log_level=settings.log_level.lower()
    )


if __name__ == "__main__":
    main()
