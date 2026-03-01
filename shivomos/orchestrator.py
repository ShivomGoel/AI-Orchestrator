"""
Orchestrator for AI Agent Orchestrator.
Routes Slack messages to appropriate agents and handles responses.
"""

import re
from typing import Optional, Dict, Any, Tuple
import logging

from .agent_registry import get_registry
from .agents.base_agent import BaseAgent, AgentContext
from .database import get_database


logger = logging.getLogger("shivomos.orchestrator")


class Orchestrator:
    """
    Main orchestrator that routes messages to agents.
    
    Parses Slack message format: "/agent_name command"
    Routes to the appropriate agent and returns the response.
    """
    
    # Pattern to match /agent_name command
    COMMAND_PATTERN = re.compile(r"^/(\w+)\s*(.*)$", re.DOTALL)
    
    # Default channel for proactive messages
    DEFAULT_CHANNEL = "general"
    
    def __init__(self):
        """Initialize the orchestrator."""
        self.logger = logging.getLogger("shivomos.orchestrator")
        self.registry = get_registry()
    
    async def handle_message(
        self,
        message: str,
        user_id: Optional[str] = None,
        channel_id: Optional[str] = None
    ) -> Tuple[Optional[str], Optional[str]]:
        """
        Handle an incoming Slack message.
        
        Parses the message to extract agent name and command,
        routes to the appropriate agent, and returns response.
        
        Args:
            message: Raw message text from Slack
            user_id: Slack user ID who sent the message
            channel_id: Slack channel ID where message was sent
            
        Returns:
            Tuple of (response_text, channel_id)
            Returns (None, None) if message should be ignored
        """
        # Parse command
        parsed = self._parse_command(message)
        
        if not parsed:
            # Not a valid command, ignore
            self.logger.debug(f"Invalid command format: {message}")
            return None, None
        
        agent_name, command = parsed
        
        # Look up agent
        agent = self.registry.get_agent(agent_name)
        
        if not agent:
            # Unknown agent
            available = [a["name"] for a in self.registry.list_agents()]
            return (
                f"Unknown agent: {agent_name}\n"
                f"Available agents: {', '.join(available)}\n"
                f"Use /help for all commands",
                channel_id
            )
        
        # Create context
        context = AgentContext(
            user_id=user_id,
            channel_id=channel_id,
            database=await get_database()
        )
        
        # Handle the message
        try:
            response = await self._execute_agent(
                agent,
                command,
                context,
                user_id=user_id,
                channel_id=channel_id
            )
            
            return response, channel_id
            
        except Exception as e:
            self.logger.error(
                f"Error handling message for agent {agent_name}: {e}"
            )
            return (
                f"⚠️ An error occurred while processing your request.\n"
                f"Please try again later.",
                channel_id
            )
    
    def _parse_command(self, message: str) -> Optional[Tuple[str, str]]:
        """
        Parse a Slack command into agent name and arguments.
        
        Args:
            message: Raw message text
            
        Returns:
            Tuple of (agent_name, command) or None if invalid
        """
        if not message:
            return None
        
        message = message.strip()
        
        # Check if it starts with /
        if not message.startswith("/"):
            return None
        
        match = self.COMMAND_PATTERN.match(message)
        
        if not match:
            return None
        
        agent_name = match.group(1).lower()
        command = match.group(2).strip()
        
        return agent_name, command
    
    async def _execute_agent(
        self,
        agent: BaseAgent,
        command: str,
        context: AgentContext,
        user_id: Optional[str] = None,
        channel_id: Optional[str] = None
    ) -> str:
        """
        Execute agent handler and log the interaction.
        
        Args:
            agent: Agent instance to execute
            command: Command to pass to agent
            context: Agent context
            user_id: User ID for logging
            channel_id: Channel ID for logging
            
        Returns:
            Agent response string
        """
        # Log the incoming message
        db = context.database
        if db:
            try:
                await db.log_agent_event(
                    agent_name=agent.name,
                    event_type="message",
                    message=command,
                    response=None,
                    user_id=user_id,
                    channel_id=channel_id
                )
            except Exception as e:
                self.logger.warning(f"Failed to log event: {e}")
        
        # Execute agent
        response = agent.handle_message(command)
        
        # Log the response
        if db:
            try:
                await db.log_agent_event(
                    agent_name=agent.name,
                    event_type="response",
                    message=command,
                    response=response,
                    user_id=user_id,
                    channel_id=channel_id
                )
            except Exception as e:
                self.logger.warning(f"Failed to log response: {e}")
        
        # Save agent state
        if db:
            try:
                await db.save_agent_state(
                    agent_name=agent.name,
                    state_data=agent.save_state()
                )
            except Exception as e:
                self.logger.warning(f"Failed to save agent state: {e}")
        
        return response
    
    async def run_periodic_checks(
        self,
        channel_id: Optional[str] = None
    ) -> Dict[str, str]:
        """
        Run periodic checks on all agents and collect proactive messages.
        
        Called by the scheduler to allow agents to send proactive messages.
        
        Args:
            channel_id: Optional channel to send messages to
            
        Returns:
            Dictionary of agent_name -> message
        """
        messages = {}
        
        for agent in self.registry.get_all_agents().values():
            try:
                # Load agent state from database
                db = await get_database()
                state_json = await db.get_agent_state(agent.name)
                if state_json:
                    agent.load_state(state_json)
                
                # Run periodic check
                proactive_message = agent.periodic_check()
                
                if proactive_message:
                    messages[agent.name] = proactive_message
                    self.logger.info(
                        f"Agent {agent.name} sent proactive message"
                    )
                
                # Save updated state
                if db:
                    await db.save_agent_state(
                        agent_name=agent.name,
                        state_data=agent.save_state()
                    )
                    
            except Exception as e:
                self.logger.error(
                    f"Error in periodic check for {agent.name}: {e}"
                )
        
        return messages
    
    def get_help(self) -> str:
        """
        Get help text showing all available agents.
        
        Returns:
            Formatted help message
        """
        agents = self.registry.list_agents()
        
        lines = [
            "🤖 *AI Agent Orchestrator*\n",
            "Available agents:",
            ""
        ]
        
        for agent_info in agents:
            lines.append(f"• /{agent_info['name']} - {agent_info['description']}")
        
        lines.extend([
            "",
            "Use /<agent> help for specific agent commands"
        ])
        
        return "\n".join(lines)


# Global orchestrator instance
_orchestrator: Optional[Orchestrator] = None


def get_orchestrator() -> Orchestrator:
    """
    Get the global orchestrator instance.
    
    Returns:
        Orchestrator: Global orchestrator
    """
    global _orchestrator
    if _orchestrator is None:
        _orchestrator = Orchestrator()
    return _orchestrator
