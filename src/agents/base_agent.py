"""
Base Travel Agent with Gemini LLM (CrewAI-compatible)
"""

from crewai import Agent
from typing import List, Optional
import os
import logging

logger = logging.getLogger(__name__)

class BaseTravelAgent:
    """Base class for all travel agents with Gemini LLM"""
    
    def __init__(self, use_gemini: bool = True, model: str = "gemini/gemini-1.5-flash"):
        """
        Initialize base agent with Gemini LLM using CrewAI's LiteLLM format
        
        Args:
            use_gemini: If True, use Gemini; if False, fallback to OpenAI
            model: Gemini model in LiteLLM format (default: "gemini/gemini-1.5-flash")
                   Other options: "gemini/gemini-1.5-pro", "gemini/gemini-pro"
        """
        self.use_gemini = use_gemini
        self.model = model
        
        if use_gemini:
            # Use Gemini via CrewAI's LiteLLM string format
            self.llm_string = model
            self._validate_gemini_config()
        else:
            # Fallback to OpenAI (if needed)
            self.llm_string = "openai/gpt-3.5-turbo"
            logger.info("Using OpenAI as fallback LLM")
        
        # Initialize tools (will be overridden by child classes)
        self.tools = []
        
        # Log configuration
        self._log_config()
    
    def _validate_gemini_config(self):
        """Validate Gemini API key is configured"""
        api_key = os.getenv('GEMINI_API_KEY')
        
        if not api_key:
            logger.warning("GEMINI_API_KEY not found in environment variables!")
            logger.warning("   Please add it to your .env file")
            logger.warning("   Get your key from: https://makersuite.google.com/app/apikey")
            self.llm_string = None
        else:
            logger.info(f"Gemini API key found: {api_key[:10]}...")
            logger.info(f"   Using model: {self.model}")
    
    def _log_config(self):
        """Log the current configuration"""
        logger.info("=" * 50)
        logger.info("BaseTravelAgent Configuration:")
        
        if self.use_gemini and self.llm_string:
            logger.info(f"LLM: {self.llm_string}")
            logger.info(f"Format: CrewAI LiteLLM string")
        elif self.use_gemini and not self.llm_string:
            logger.warning("Gemini: Not configured (missing API key)")
        else:
            logger.info(f"LLM: {self.llm_string}")
        
        logger.info("=" * 50)
    
    def get_llm(self) -> Optional[str]:
        """
        Get the LLM string for CrewAI
        
        Returns:
            LLM string in LiteLLM format, or None if not available
        """
        return self.llm_string
    
    def create_agent(self, role: str, goal: str, backstory: str, 
                     tools: Optional[List] = None, verbose: bool = True) -> Agent:
        """
        Create a configured agent with Gemini LLM
        
        Args:
            role: Agent's role/title
            goal: Agent's objective
            backstory: Agent's background narrative
            tools: List of tools the agent can use
            verbose: Enable verbose logging
        
        Returns:
            Configured CrewAI Agent
        """
        final_tools = tools if tools is not None else self.tools
        llm_string = self.get_llm()
        
        if llm_string:
            # Pass the LLM as a string - CrewAI/LiteLLM handles the rest
            agent = Agent(
                role=role,
                goal=goal,
                backstory=backstory,
                tools=final_tools,
                llm=llm_string,  # String in LiteLLM format
                verbose=verbose,
                allow_delegation=True,
                max_iter=3,
                memory=True
            )
            logger.debug(f"Created agent '{role}' with LLM: {llm_string}")
        else:
            # Fallback: Create agent without LLM (will use mock responses)
            logger.warning(f"Creating agent '{role}' without LLM - Gemini not configured")
            agent = Agent(
                role=role,
                goal=goal,
                backstory=backstory,
                tools=final_tools,
                verbose=verbose,
                allow_delegation=True,
                max_iter=3,
                memory=True
            )
        
        return agent


# Convenience function
def create_base_agent(role: str, goal: str, backstory: str, 
                       tools: Optional[List] = None) -> Agent:
    """
    Convenience function to create a base agent with Gemini
    
    Args:
        role: Agent's role
        goal: Agent's goal
        backstory: Agent's backstory
        tools: List of tools
    
    Returns:
        Configured CrewAI Agent
    """
    base = BaseTravelAgent(use_gemini=True)
    return base.create_agent(role, goal, backstory, tools)