"""
Scheduler for AI Agent Orchestrator.
Runs periodic checks on all agents and sends proactive messages to Slack.
"""

import asyncio
from typing import Optional, Dict, Callable, Awaitable
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.interval import IntervalTrigger
import logging

from .config import get_settings
from .orchestrator import get_orchestrator


logger = logging.getLogger("shivomos.scheduler")


class AgentScheduler:
    """
    Scheduler for running periodic agent checks.
    
    Uses APScheduler to run periodic checks at configurable intervals.
    Collects proactive messages from all agents and sends them to Slack.
    """
    
    def __init__(
        self,
        slack_sender: Optional[Callable[[str, str], Awaitable[None]]] = None
    ):
        """
        Initialize the scheduler.
        
        Args:
            slack_sender: Optional async function to send messages to Slack.
                         Signature: async func(channel: str, message: str) -> None
        """
        self.settings = get_settings()
        self.logger = logging.getLogger("shivomos.scheduler")
        self._scheduler: Optional[AsyncIOScheduler] = None
        self._slack_sender = slack_sender
        self._is_running = False
    
    def set_slack_sender(
        self,
        sender: Callable[[str, str], Awaitable[None]]
    ) -> None:
        """
        Set the Slack message sender function.
        
        Args:
            sender: Async function to send messages to Slack
        """
        self._slack_sender = sender
        self.logger.info("Slack sender set")
    
    async def start(self) -> None:
        """
        Start the scheduler.
        
        Creates and starts the APScheduler with interval trigger.
        """
        if self._is_running:
            self.logger.warning("Scheduler already running")
            return
        
        self._scheduler = AsyncIOScheduler()
        
        # Add periodic job
        interval_seconds = self.settings.scheduler_interval_seconds
        self._scheduler.add_job(
            self._run_periodic_checks,
            trigger=IntervalTrigger(seconds=interval_seconds),
            id="periodic_agent_checks",
            name="Run periodic agent checks",
            replace_existing=True
        )
        
        self._scheduler.start()
        self._is_running = True
        
        self.logger.info(
            f"Scheduler started with {interval_seconds}s interval"
        )
    
    async def stop(self) -> None:
        """
        Stop the scheduler gracefully.
        """
        if not self._is_running or not self._scheduler:
            self.logger.warning("Scheduler not running")
            return
        
        self._scheduler.shutdown(wait=True)
        self._is_running = False
        self.logger.info("Scheduler stopped")
    
    async def _run_periodic_checks(self) -> None:
        """
        Run periodic checks on all agents.
        
        This is the main job that runs at the configured interval.
        Calls each agent's periodic_check() method and sends
        any proactive messages to Slack.
        """
        self.logger.debug("Running periodic agent checks")
        
        try:
            # Get orchestrator and run checks
            orchestrator = get_orchestrator()
            messages = await orchestrator.run_periodic_checks()
            
            # Send proactive messages to Slack
            if messages and self._slack_sender:
                for agent_name, message in messages.items():
                    try:
                        # Use default channel or let orchestrator decide
                        channel = "general"  # Default channel
                        await self._slack_sender(channel, message)
                        self.logger.info(
                            f"Sent proactive message from {agent_name}"
                        )
                    except Exception as e:
                        self.logger.error(
                            f"Failed to send message from {agent_name}: {e}"
                        )
            
            elif messages and not self._slack_sender:
                self.logger.warning(
                    "No slack sender configured, cannot send proactive messages"
                )
                
        except Exception as e:
            self.logger.error(f"Error in periodic checks: {e}")
    
    async def trigger_now(self) -> Dict[str, str]:
        """
        Manually trigger periodic checks (for testing).
        
        Returns:
            Dictionary of agent messages
        """
        self.logger.info("Manual trigger for periodic checks")
        
        orchestrator = get_orchestrator()
        return await orchestrator.run_periodic_checks()
    
    @property
    def is_running(self) -> bool:
        """Check if scheduler is running."""
        return self._is_running
    
    @property
    def interval_seconds(self) -> int:
        """Get current interval in seconds."""
        return self.settings.scheduler_interval_seconds


# Global scheduler instance
_scheduler: Optional[AgentScheduler] = None


def get_scheduler(
    slack_sender: Optional[Callable[[str, str], Awaitable[None]]] = None
) -> AgentScheduler:
    """
    Get the global scheduler instance.
    
    Args:
        slack_sender: Optional Slack sender function
        
    Returns:
        AgentScheduler: Global scheduler
    """
    global _scheduler
    if _scheduler is None:
        _scheduler = AgentScheduler(slack_sender=slack_sender)
    elif slack_sender:
        _scheduler.set_slack_sender(slack_sender)
    return _scheduler


async def start_scheduler(
    slack_sender: Optional[Callable[[str, str], Awaitable[None]]] = None
) -> AgentScheduler:
    """
    Convenience function to get and start the scheduler.
    
    Args:
        slack_sender: Optional Slack sender function
        
    Returns:
        AgentScheduler: Started scheduler
    """
    scheduler = get_scheduler(slack_sender)
    await scheduler.start()
    return scheduler
