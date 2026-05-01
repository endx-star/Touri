# src/agents/flight_agent.py

from .base_agent import BaseTravelAgent
from crewai import Agent
from ..tools.flight_tool import FlightAPITool
from ..tools.currency_tool import CurrencyConverterTool


class FlightAgent(BaseTravelAgent):
    """Agent specialized in flight search using Groq"""

    def __init__(self, model: str = "llama-70b", temperature: float = 0.7):
        super().__init__(model=model, temperature=temperature)
        self.flight_tool = FlightAPITool()
        self.currency_tool = CurrencyConverterTool()
        self.tools = [self.flight_tool, self.currency_tool]

    def create(self) -> Agent:
        return self.create_agent(
            role="Flight Specialist",
            goal="Find the best single flight option using the flight search tool. Return ONLY one flight as JSON: {\"flights\": [{...}]}.",
            backstory="You are a flight search expert. Always call the flight tool and return the best result as JSON."
        )
