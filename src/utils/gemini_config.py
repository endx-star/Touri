"""
Google Gemini LLM configuration for CrewAI agents
"""

import os
from langchain_google_genai import ChatGoogleGenerativeAI
from typing import Optional

class GeminiLLM:
    """Configuration for Google Gemini language model"""
    
    def __init__(self, model: str = "gemini-1.5-flash", temperature: float = 0.7):
        """
        Initialize Gemini LLM
        
        Args:
            model: Gemini model name (gemini-1.5-flash, gemini-1.5-pro, gemini-pro)
            temperature: Controls randomness (0.0 to 1.0)
        """
        self.api_key = os.getenv('GEMINI_API_KEY')
        
        if not self.api_key:
            raise ValueError(
                "GEMINI_API_KEY not found in environment variables. "
                "Please add it to your .env file."
            )
        
        self.llm = ChatGoogleGenerativeAI(
            model=model,
            temperature=temperature,
            google_api_key=self.api_key,
            verbose=True
        )
    
    def get_llm(self):
        """Return the configured LLM instance"""
        return self.llm

# Common model configurations
GEMINI_FLASH = GeminiLLM(model="gemini-1.5-flash", temperature=0.7).get_llm()
GEMINI_PRO = GeminiLLM(model="gemini-1.5-pro", temperature=0.7).get_llm()
GEMINI_FLASH_LOW_TEMP = GeminiLLM(model="gemini-1.5-flash", temperature=0.2).get_llm()