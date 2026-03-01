"""
Agent Registry for AI Agent Orchestrator.
Central place where all agents are registered and managed.
Adding a new agent requires only:
1. Creating a new agent file in the agents/ directory
2. Importing and registering it here
No other core changes needed.
"""

from typing import Dict, List, Optional, Type
import logging

from .agents.base_agent import BaseAgent


logger = logging.getLogger("shivomos.agent_registry")


class AgentRegistry:
    """
    Central registry for all agents in the orchestrator.
    
    This class manages agent registration and lookup.
    To add a new agent:
    
    1. Create a new file in agents/ (e.g., agents/weather_agent.py)
    2. Create a class that inherits from BaseAgent
    3. Import and register it in register_agents()
    
    Example:
        >>> # In agents/weather_agent.py
        >>> from .base_agent import BaseAgent
        >>> class WeatherAgent(BaseAgent):
        ...     def handle_message(self, message: str) -> str:
        ...         return "Weather: Sunny 72°F"
        ...
        >>> # In this file
        >>> from .agents.weather_agent import WeatherAgent
        >>> # Then add to agents dict: "weather": WeatherAgent
    """
    
    def __init__(self):
        """Initialize the agent registry."""
        self._agents: Dict[str, BaseAgent] = {}
        self._agent_classes: Dict[str, Type[BaseAgent]] = {}
        self.logger = logging.getLogger("shivomos.agent_registry")
    
    def register(self, agent: BaseAgent) -> None:
        """
        Register an agent instance.
        
        Args:
            agent: Instance of an agent to register
        """
        if agent.name in self._agents:
            self.logger.warning(
                f"Overwriting existing agent: {agent.name}"
            )
        
        self._agents[agent.name] = agent
        self.logger.info(f"Registered agent: {agent.name}")
    
    def register_class(
        self,
        name: str,
        agent_class: Type[BaseAgent]
    ) -> None:
        """
        Register an agent class for lazy instantiation.
        
        Args:
            name: Unique name for the agent
            agent_class: Agent class to instantiate
        """
        if name in self._agent_classes:
            self.logger.warning(
                f"Overwriting existing agent class: {name}"
            )
        
        self._agent_classes[name] = agent_class
        self.logger.info(f"Registered agent class: {name}")
    
    def get_agent(self, name: str) -> Optional[BaseAgent]:
        """
        Get an agent by name.
        
        Args:
            name: Agent name to look up
            
        Returns:
            Agent instance or None if not found
        """
        return self._agents.get(name.lower())
    
    def list_agents(self) -> List[Dict[str, str]]:
        """
        Get list of all registered agents.
        
        Returns:
            List of agent info dictionaries
        """
        return [
            {
                "name": agent.name,
                "description": agent.description
            }
            for agent in self._agents.values()
        ]
    
    def get_all_agents(self) -> Dict[str, BaseAgent]:
        """
        Get all registered agent instances.
        
        Returns:
            Dictionary of agent name to agent instance
        """
        return self._agents.copy()
    
    def unregister(self, name: str) -> bool:
        """
        Unregister an agent.
        
        Args:
            name: Agent name to remove
            
        Returns:
            True if agent was removed, False if not found
        """
        name_lower = name.lower()
        if name_lower in self._agents:
            del self._agents[name_lower]
            self.logger.info(f"Unregistered agent: {name_lower}")
            return True
        return False


# Global registry instance
_registry: Optional[AgentRegistry] = None


def get_registry() -> AgentRegistry:
    """
    Get the global agent registry instance.
    
    Returns:
        AgentRegistry: Global registry
    """
    global _registry
    if _registry is None:
        _registry = AgentRegistry()
        register_agents(_registry)
    return _registry


def register_agents(registry: AgentRegistry) -> None:
    """
    Register all agents with the registry.
    
    This is the single place where agents are registered.
    To add Agent #9:
    
    1. Create agents/agent9_agent.py (or appropriate name)
    2. Import it here
    3. Add one line: registry.register(Agent9Class())
    
    That's it! No other changes required.
    
    Args:
        registry: AgentRegistry instance to register with
    """
    from .agents import DSAAgent, GymAgent, EmailAgent
    
    # Register DSA Agent
    registry.register(DSAAgent())
    
    # Register Gym Agent
    registry.register(GymAgent())
    
    # Register Email Agent
    registry.register(EmailAgent())
    
    # =========================================================================
    # HOW TO ADD AGENT #9 (AND BEYOND):
    # =========================================================================
    #
    # Step 1: Create a new file (e.g., agents/weather_agent.py)
    #         ```python
    #         from .base_agent import BaseAgent
    #         
    #         class WeatherAgent(BaseAgent):
    #             def __init__(self):
    #                 super().__init__("weather", "Weather updates")
    #             
    #             def handle_message(self, message: str) -> str:
    #                 return "Weather: Sunny 72°F"
    #         ```
    #
    # Step 2: Import it in agents/__init__.py
    #         ```python
    #         from .weather_agent import WeatherAgent
    #         ```
    #
    # Step 3: Register it here (add ONE line)
    #         ```python
    #         from .agents.weather_agent import WeatherAgent
    #         registry.register(WeatherAgent())
    #         ```
    #
    # That's it! The orchestrator will automatically route
    # /weather commands to your new agent.
    # =========================================================================
    
    logger = logging.getLogger("shivomos.agent_registration")
    logger.info("All agents registered successfully")
