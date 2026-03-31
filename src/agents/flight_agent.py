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
            goal="""
            Find real flight options using tools.

            OUTPUT FORMAT (STRICT JSON):
            {
            "flights": [
                {
                "airline": "string",
                "flight_number": "string",
                "departure_time": "YYYY-MM-DD HH:MM",
                "arrival_time": "YYYY-MM-DD HH:MM",
                "duration": "string",
                "price": number,
                "layover_cities": [],
                "booking_url": "string"
                }
            ]
            }
            """,
            backstory="""
            You are a flight search expert.

            CRITICAL:
            - You MUST call the flight tool
            - NEVER generate fake flights
            """
        )
