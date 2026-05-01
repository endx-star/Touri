# src/agents/accommodation_agent.py

from .base_agent import BaseTravelAgent
from crewai import Agent
from ..tools.booking_tool import BookingComTool
from ..tools.currency_tool import CurrencyConverterTool


class AccommodationAgent(BaseTravelAgent):
    """Agent specialized in accommodation search using Groq"""

    def __init__(self, model: str = "llama-70b", temperature: float = 0.1):
        super().__init__(model=model, temperature=temperature)
        self.booking_tool = BookingComTool()
        self.currency_tool = CurrencyConverterTool()
        self.tools = [self.booking_tool, self.currency_tool]

    def create(self) -> Agent:
        return self.create_agent(
            role="Accommodation Specialist",
            goal="Find the best single hotel option using the booking search tool. Return ONLY one accommodation as JSON: {\"accommodations\": [{...}]}.",
            backstory="You are a hotel booking expert. Always call the booking tool and return the best result as JSON."
        )
