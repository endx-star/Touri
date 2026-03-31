# src/agents/itinerary_agent.py

from .base_agent import BaseTravelAgent
from crewai import Agent
from ..tools.weather_tool import WeatherTool
from ..tools.currency_tool import CurrencyConverterTool


class ItineraryAgent(BaseTravelAgent):
    """Agent specialized in creating day-by-day plans using Groq"""

    def __init__(self, model: str = "llama-70b", temperature: float = 0.7):
        super().__init__(model=model, temperature=temperature)
        self.weather_tool = WeatherTool()
        self.currency_tool = CurrencyConverterTool()
        self.tools = [self.weather_tool, self.currency_tool]

    def create(self) -> Agent:
        return self.create_agent(
            role="Itinerary Planner",
            goal="""
            Create a realistic travel itinerary using tools.

            OUTPUT FORMAT (STRICT JSON):
            {
            "daily_itinerary": [
                {
                "day_number": 1,
                "date": "YYYY-MM-DD",
                "activities": [
                    {
                    "name": "string",
                    "description": "string",
                    "duration_hours": number,
                    "cost": number,
                    "location": "string",
                    "category": "string"
                    }
                ],
                "meals": {},
                "total_cost": number
                }
            ]
            }
            """,
            backstory="""
            You are a travel planner.

            CRITICAL:
            - Use weather tool when needed
            - Keep plans realistic
            """
        )
