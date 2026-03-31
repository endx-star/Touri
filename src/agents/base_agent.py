# src/agents/base_agent.py
"""
Base Travel Agent with Groq LLM 
"""

from crewai import Agent
from typing import List, Optional
import os
import logging

logger = logging.getLogger(__name__)


class BaseTravelAgent:
    """Base class for all travel agents with Groq LLM"""

    # Groq available models
    GROQ_MODELS = {
        "llama-70b": "llama-3.3-70b-versatile",     # Most capable, best tool calling
        "llama-8b": "llama-3.1-8b-instant",         # Fast, lightweight
        "gpt-oss-120b": "openai/gpt-oss-120b",      # High performance
        "gpt-oss-20b": "openai/gpt-oss-20b",        # Fast, good balance
        "llama-4-scout": "meta-llama/llama-4-scout-17b-16e-instruct",  # Preview
        "qwen3": "qwen/qwen3-32b",                  # Preview
    }

    def __init__(self, model: str = "llama-70b", temperature: float = 0.3):
        """
        Initialize base agent with Groq LLM

        Args:
            model: Groq model type - "llama-70b", "llama-8b", "mixtral", "gemma", "deepseek-r1", "qwen"
            temperature: Temperature for generation (0.0 to 1.0)
        """
        self.temperature = temperature

        # Get full model name from shorthand
        if model in self.GROQ_MODELS:
            self.model_name = self.GROQ_MODELS[model]
        else:
            self.model_name = model  # Allow direct model name if provided

        # Validate Groq configuration
        self._validate_groq_config()

        # Initialize tools (will be overridden by child classes)
        self.tools = []

        # Log configuration
        self._log_config()

    def _validate_groq_config(self):
        """Validate Groq API key is configured"""
        api_key = os.getenv('GROQ_API_KEY')

        if not api_key:
            logger.error("GROQ_API_KEY not found in environment variables!")
            logger.error("Please add it to your .env file")
            logger.error("Get your key from: https://console.groq.com/keys")
            self.llm_string = None
        else:
            logger.info(f"Groq API key found: {api_key[:10]}...")
            # Set the LLM string with groq/ prefix for LiteLLM
            self.llm_string = f"groq/{self.model_name}"

    def _log_config(self):
        """Log the current configuration"""
        logger.info("=" * 50)
        logger.info("BaseTravelAgent Configuration:")

        if self.llm_string:
            logger.info(f"LLM Provider: Groq")
            logger.info(f"Model: {self.model_name}")
            logger.info(f"Temperature: {self.temperature}")
            logger.info(f"Format: {self.llm_string}")
        else:
            logger.warning("Groq: Not configured (missing API key)")

        logger.info("=" * 50)

    def get_llm(self) -> Optional[str]:
        """
        Get the LLM string for CrewAI

        Returns:
            LLM string (groq/{model_name}) or None if not available
        """
        return self.llm_string

    def create_agent(self, role: str, goal: str, backstory: str,
                     tools: Optional[List] = None, verbose: bool = True,
                     allow_delegation: bool = True,
                     max_iter: int = 3) -> Agent:
        """
        Create a configured agent with Groq LLM

        Args:
            role: Agent's role/title
            goal: Agent's objective
            backstory: Agent's background narrative
            tools: List of tools the agent can use
            verbose: Enable verbose logging
            allow_delegation: Allow agent to delegate tasks
            max_iter: Maximum iterations for the agent

        Returns:
            Configured CrewAI Agent
        """
        final_tools = tools if tools is not None else self.tools
        llm_string = self.get_llm()

        if llm_string:
            # Pass the LLM as a string with groq/ prefix for LiteLLM
            enhanced_goal = (
                f"{goal}\n\n"
                "CRITICAL RULES:\n"
                "- You MUST use available tools to get real data\n"
                "- DO NOT fabricate or assume any data\n"
                "- ALWAYS return ONLY valid JSON\n"
                "- NO explanations, NO markdown, NO extra text"
            )
            agent = Agent(
                role=role,
                goal=enhanced_goal,
                backstory=backstory,
                tools=final_tools,
                llm=llm_string,  # Format: groq/llama-3.3-70b-versatile
                verbose=verbose,
                allow_delegation=False,
                max_iter=max_iter,
                memory=False,  # IMPORTANT: Disable memory to avoid OpenAI embeddings
            )
            logger.debug(
                f"Created agent '{role}' with Groq LLM: {self.model_name}")
        else:
            # No LLM available
            logger.warning(
                f"Groq API key required for real responses")

        return agent

    def get_available_models(self) -> dict:
        """Get available Groq models"""
        return self.GROQ_MODELS


# Convenience function
def create_base_agent(role: str, goal: str, backstory: str,
                      tools: Optional[List] = None,
                      model: str = "llama-70b",
                      temperature: float = 0.3) -> Agent:
    """
    Convenience function to create a base agent with Groq

    Args:
        role: Agent's role
        goal: Agent's goal
        backstory: Agent's backstory
        tools: List of tools
        model: Groq model - "llama-70b", "llama-8b"
        temperature: Temperature for generation

    Returns:
        Configured CrewAI Agent
    """
    base = BaseTravelAgent(model=model, temperature=temperature)
    return base.create_agent(role, goal, backstory, tools)
