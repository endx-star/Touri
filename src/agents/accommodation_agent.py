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
            goal="""
            Find real accommodations using tools.

            OUTPUT FORMAT (STRICT JSON):
            {
            "accommodations": [
                {
                "name": "string",
                "type": "string",
                "address": "string",
                "price_per_night": number,
                "total_price": number,
                "amenities": [],
                "booking_url": "string"
                }
            ]
            }
            """,
            backstory="""
            You are a hotel booking expert.

            CRITICAL:
            - MUST use booking tool
            - DO NOT invent accommodations
            """
        )
