"""
Base Agent abstract class for AI Agent Orchestrator.
All agents must inherit from this class and implement required methods.
Agents are completely independent of Slack and other external systems.
"""

from abc import ABC, abstractmethod
from typing import Optional, Dict, Any
from datetime import datetime
import json
import logging


logger = logging.getLogger("shivomos.agents")


class BaseAgent(ABC):
    """
    Abstract base class for all agents in the orchestrator.
    
    Agents handle their own business logic and are completely decoupled
    from Slack and other external systems. They communicate via simple
    string messages and optionally return proactive messages.
    
    Attributes:
        name: Unique identifier for the agent (e.g., 'dsa', 'gym', 'email')
        description: Human-readable description of what the agent does
    
    Example:
        >>> class MyAgent(BaseAgent):
        ...     def __init__(self):
        ...         super().__init__("my_agent", "My custom agent")
        ...     
        ...     def handle_message(self, message: str) -> str:
        ...         return f"Processed: {message}"
    """
    
    def __init__(self, name: str, description: str):
        """
        Initialize the agent.
        
        Args:
            name: Unique identifier for the agent (lowercase, underscores allowed)
            description: Human-readable description
        """
        self.name = name
        self.description = description
        self._state: Dict[str, Any] = {}
        self.logger = logging.getLogger(f"shivomos.agents.{name}")
    
    @abstractmethod
    def handle_message(self, message: str) -> str:
        """
        Handle an incoming message routed to this agent.
        
        This is the main entry point for agent logic. The agent should
        process the message and return a response string.
        
        Args:
            message: The message content (without the /agent_name prefix)
                    
        Returns:
            str: Response message to send back to the user
        """
        pass
    
    def periodic_check(self) -> Optional[str]:
        """
        Perform periodic health check or proactive message generation.
        
        Called by the scheduler at regular intervals. Agents can optionally
        return a message to be sent proactively to Slack.
        
        Returns:
            Optional[str]: Message to send proactively, or None to skip
        """
        return None
    
    def get_state(self) -> Dict[str, Any]:
        """
        Get the current state of the agent.
        
        Returns:
            Dict containing agent state
        """
        return self._state.copy()
    
    def set_state(self, state: Dict[str, Any]) -> None:
        """
        Update the agent's internal state.
        
        Args:
            state: New state dictionary
        """
        self._state = state.copy()
    
    def load_state(self, state_json: Optional[str]) -> None:
        """
        Load agent state from JSON string (typically from database).
        
        Args:
            state_json: JSON string containing state data
        """
        if state_json:
            try:
                self._state = json.loads(state_json)
            except json.JSONDecodeError:
                self.logger.warning(f"Failed to parse state JSON: {state_json}")
                self._state = {}
    
    def save_state(self) -> str:
        """
        Serialize agent state to JSON string (for database storage).
        
        Returns:
            JSON string of current state
        """
        return json.dumps(self._state)
    
    @property
    def help_text(self) -> str:
        """
        Get help text for this agent.
        
        Returns:
            Formatted help string
        """
        return f"/{self.name} - {self.description}"
    
    def __repr__(self) -> str:
        return f"<{self.__class__.__name__}(name='{self.name}', description='{self.description}')>"


class AgentContext:
    """
    Context object passed to agents containing additional information.
    Provides access to shared resources without coupling agents to them.
    """
    
    def __init__(
        self,
        user_id: Optional[str] = None,
        channel_id: Optional[str] = None,
        database=None,
        llm_client=None
    ):
        """
        Initialize agent context.
        
        Args:
            user_id: Slack user ID who sent the message
            channel_id: Slack channel where message was sent
            database: Database instance for persistence
            llm_client: LLM client for AI-powered responses
        """
        self.user_id = user_id
        self.channel_id = channel_id
        self.database = database
        self.llm_client = llm_client
        self.timestamp = datetime.utcnow()
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert context to dictionary."""
        return {
            "user_id": self.user_id,
            "channel_id": self.channel_id,
            "timestamp": self.timestamp.isoformat()
        }
