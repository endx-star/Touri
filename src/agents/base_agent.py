from crewai import Agent
from typing import List, Optional
from ..utils.gemini_config import GeminiLLM
import os

class BaseTravelAgent:
    """Base class for all travel agents with Gemini LLM"""
    
    def __init__(self, use_gemini: bool = True, model: str = "gemini-1.5-flash"):
        """
        Initialize base agent with Gemini LLM
        
        Args:
            use_gemini: If True, use Gemini; if False, fallback to OpenAI
            model: Gemini model to use
        """
        self.use_gemini = use_gemini
        
        if use_gemini:
            # Use Gemini
            gemini_config = GeminiLLM(model=model)
            self.llm = gemini_config.get_llm()
        else:
            # Fallback to OpenAI (if needed)
            from langchain_openai import ChatOpenAI
            self.llm = ChatOpenAI(
                model="gpt-3.5-turbo",
                temperature=0.7,
                api_key=os.getenv('OPENAI_API_KEY')
            )
        
        # Initialize tools (will be overridden by child classes)
        self.tools = []
    
    def create_agent(self, role: str, goal: str, backstory: str, 
                     tools: Optional[List] = None, verbose: bool = True) -> Agent:
        """Create a configured agent with Gemini LLM"""
        
        final_tools = tools if tools is not None else self.tools
        
        return Agent(
            role=role,
            goal=goal,
            backstory=backstory,
            tools=final_tools,
            llm=self.llm,  # Use Gemini LLM
            verbose=verbose,
            allow_delegation=True,
            max_iter=3,
            memory=True
        )