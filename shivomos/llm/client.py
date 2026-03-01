"""
LLM Client layer for AI Agent Orchestrator.
Provides a pluggable interface for different LLM providers.
Includes mock implementation for testing and development.
"""

from abc import ABC, abstractmethod
from typing import Optional, List, Dict, Any
import asyncio
import logging

from ..config import get_settings


logger = logging.getLogger("shivomos.llm")


class BaseLLMClient(ABC):
    """Abstract base class for LLM clients."""
    
    @abstractmethod
    async def generate(
        self,
        prompt: str,
        system_message: Optional[str] = None,
        **kwargs
    ) -> str:
        """
        Generate a response from the LLM.
        
        Args:
            prompt: User prompt
            system_message: Optional system message
            **kwargs: Additional provider-specific parameters
            
        Returns:
            Generated response string
        """
        pass
    
    @abstractmethod
    async def chat(
        self,
        messages: List[Dict[str, str]],
        **kwargs
    ) -> str:
        """
        Generate a response using chat format.
        
        Args:
            messages: List of message dictionaries with 'role' and 'content'
            **kwargs: Additional provider-specific parameters
            
        Returns:
            Generated response string
        """
        pass


class MockLLMClient(BaseLLMClient):
    """
    Mock LLM client for testing and development.
    Returns predefined responses based on keywords.
    """
    
    def __init__(self):
        self.logger = logging.getLogger("shivomos.llm.mock")
        self.call_count = 0
    
    async def generate(
        self,
        prompt: str,
        system_message: Optional[str] = None,
        **kwargs
    ) -> str:
        """Generate a mock response."""
        self.call_count += 1
        self.logger.info(f"Mock LLM called (count: {self.call_count})")
        
        # Simulate async operation
        await asyncio.sleep(0.1)
        
        prompt_lower = prompt.lower()
        
        # Return contextual mock responses
        if "dsa" in prompt_lower or "algorithm" in prompt_lower:
            return "This is a mock DSA response. Consider using binary search for O(log n) lookup."
        elif "gym" in prompt_lower or "workout" in prompt_lower:
            return "This is a mock Gym response. Remember to warm up before exercising!"
        elif "email" in prompt_lower:
            return "This is a mock Email response. Your emails are being monitored."
        else:
            return f"Mock response to: {prompt[:50]}..."
    
    async def chat(
        self,
        messages: List[Dict[str, str]],
        **kwargs
    ) -> str:
        """Generate a mock chat response."""
        self.call_count += 1
        self.logger.info(f"Mock LLM chat called (count: {self.call_count})")
        
        # Simulate async operation
        await asyncio.sleep(0.1)
        
        # Get last user message
        user_messages = [m for m in messages if m.get("role") == "user"]
        if user_messages:
            last_message = user_messages[-1].get("content", "")
            return await self.generate(last_message)
        
        return "Mock chat response"


class OpenAILLMClient(BaseLLMClient):
    """
    OpenAI LLM client implementation.
    Requires openai package and API key.
    """
    
    def __init__(self, api_key: Optional[str] = None, model: Optional[str] = None):
        """
        Initialize OpenAI client.
        
        Args:
            api_key: OpenAI API key (defaults to settings)
            model: Model name (defaults to settings)
        """
        settings = get_settings()
        self.api_key = api_key or settings.openai_api_key
        self.model = model or settings.openai_model
        self.logger = logging.getLogger("shivomos.llm.openai")
        
        if not self.api_key:
            raise ValueError("OpenAI API key is required")
    
    async def generate(
        self,
        prompt: str,
        system_message: Optional[str] = None,
        **kwargs
    ) -> str:
        """Generate response using OpenAI."""
        from openai import AsyncOpenAI
        
        client = AsyncOpenAI(api_key=self.api_key)
        
        messages = []
        if system_message:
            messages.append({"role": "system", "content": system_message})
        messages.append({"role": "user", "content": prompt})
        
        response = await client.chat.completions.create(
            model=self.model,
            messages=messages,
            **kwargs
        )
        
        return response.choices[0].message.content
    
    async def chat(
        self,
        messages: List[Dict[str, str]],
        **kwargs
    ) -> str:
        """Generate chat response using OpenAI."""
        from openai import AsyncOpenAI
        
        client = AsyncOpenAI(api_key=self.api_key)
        
        response = await client.chat.completions.create(
            model=self.model,
            messages=messages,
            **kwargs
        )
        
        return response.choices[0].message.content


class AnthropicLLMClient(BaseLLMClient):
    """
    Anthropic Claude LLM client implementation.
    Requires anthropic package and API key.
    """
    
    def __init__(self, api_key: Optional[str] = None, model: Optional[str] = None):
        """
        Initialize Anthropic client.
        
        Args:
            api_key: Anthropic API key (defaults to settings)
            model: Model name (defaults to settings)
        """
        settings = get_settings()
        self.api_key = api_key or settings.anthropic_api_key
        self.model = model or settings.anthropic_model
        self.logger = logging.getLogger("shivomos.llm.anthropic")
        
        if not self.api_key:
            raise ValueError("Anthropic API key is required")
    
    async def generate(
        self,
        prompt: str,
        system_message: Optional[str] = None,
        **kwargs
    ) -> str:
        """Generate response using Anthropic Claude."""
        from anthropic import AsyncAnthropic
        
        client = AsyncAnthropic(api_key=self.api_key)
        
        # Convert to Anthropic format
        messages = [{"role": "user", "content": prompt}]
        
        response = await client.messages.create(
            model=self.model,
            system=system_message,
            messages=messages,
            **kwargs
        )
        
        return response.content[0].text
    
    async def chat(
        self,
        messages: List[Dict[str, str]],
        **kwargs
    ) -> str:
        """Generate chat response using Anthropic."""
        from anthropic import AsyncAnthropic
        
        client = AsyncAnthropic(api_key=self.api_key)
        
        # Filter out system messages (handled separately in Anthropic)
        non_system = [m for m in messages if m.get("role") != "system"]
        system_msg = next((m for m in messages if m.get("role") == "system"), None)
        
        response = await client.messages.create(
            model=self.model,
            system=system_msg.get("content") if system_msg else None,
            messages=non_system,
            **kwargs
        )
        
        return response.content[0].text


def create_llm_client() -> BaseLLMClient:
    """
    Factory function to create LLM client based on configuration.
    
    Returns:
        BaseLLMClient: Configured LLM client instance
        
    Raises:
        ValueError: If provider is unknown or API key is missing
    """
    settings = get_settings()
    provider = settings.llm_provider.lower()
    
    if provider == "mock":
        return MockLLMClient()
    elif provider == "openai":
        return OpenAILLMClient()
    elif provider == "anthropic":
        return AnthropicLLMClient()
    else:
        raise ValueError(f"Unknown LLM provider: {provider}")


# Global LLM client instance
_llm_client: Optional[BaseLLMClient] = None


def get_llm_client() -> BaseLLMClient:
    """
    Get the global LLM client instance.
    
    Returns:
        BaseLLMClient: Global LLM client
    """
    global _llm_client
    if _llm_client is None:
        _llm_client = create_llm_client()
    return _llm_client


def set_llm_client(client: BaseLLMClient) -> None:
    """
    Set a custom LLM client (useful for testing/mocking).
    
    Args:
        client: LLM client instance to use
    """
    global _llm_client
    _llm_client = client
