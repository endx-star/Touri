# src/crew/travel_crew.py

from crewai import Crew, Process, Task
from typing import Dict, Any
import uuid
from datetime import datetime
from ..agents.flight_agent import FlightAgent
from ..agents.accommodation_agent import AccommodationAgent
from ..agents.itinerary_agent import ItineraryAgent
from ..models.travel_model import TravelPlan
import os
import logging
import json

logger = logging.getLogger(__name__)


def safe_parse_json(text: str):
    try:
        return json.loads(text)
    except Exception:
        logger.error("JSON parsing failed", exc_info=True)
        return {}


class TravelCrew:
    """Orchestrates the complete travel planning process with Groq LLM"""

    def __init__(self, model: str = "llama-70b", temperature: float = 0.3):
        """
        Initialize travel crew with Groq LLM

        Args:
            model: Groq model to use
            temperature: Temperature for generation
        """
        # Validate Groq configuration at startup
        if not os.getenv('GROQ_API_KEY'):
            logger.error("GROQ_API_KEY not found! Please add it to .env")
            logger.error("Get your key from: https://console.groq.com/keys")

        # Create agents with Groq LLM
        self.flight_agent = FlightAgent(
            model=model, temperature=temperature).create()
        self.accommodation_agent = AccommodationAgent(
            model=model, temperature=temperature).create()
        self.itinerary_agent = ItineraryAgent(
            model=model, temperature=temperature).create()

        logger.info(f"Travel Crew initialized with Groq model: {model}")

    def plan_trip(self, departure_city: str, destination_city: str,
                  start_date: str, end_date: str, budget: float,
                  currency: str, preferences: Any) -> Dict[str, Any]:
        """Orchestrate the multi-agent travel planning"""

        start = datetime.strptime(start_date, "%Y-%m-%d")
        end = datetime.strptime(end_date, "%Y-%m-%d")
        total_days = (end - start).days

        # Create tasks
        flight_task = Task(
            description=f"""
            Find REAL flights using your available tools.

            Route: {departure_city} → {destination_city}
            Dates: {start_date} to {end_date}
            Budget: {budget * 0.3} {currency}
            Class: {preferences.flight_class}

            ⚠️ Rules:
            - MUST use tools
            - DO NOT invent data
            - Return ONLY JSON

            Format:
            {{
              "flights": [
                {{
                  "airline": "",
                  "flight_number": "",
                  "departure_time": "",
                  "arrival_time": "",
                  "duration": "",
                  "price": 0,
                  "layover_cities": [],
                  "booking_url": ""
                }}
              ]
            }}
            """,
            agent=self.flight_agent,
            expected_output="Valid JSON flights"
        )
        accommodation_task = Task(
            description=f"""
            Find REAL accommodations using your tools.

            Location: {destination_city}
            Dates: {start_date} to {end_date}
            Budget: {budget * 0.35} {currency}
            Preference: {preferences.accommodation_preference}

            ⚠️ Return ONLY JSON:

            {{
              "accommodations": [
                {{
                  "name": "",
                  "type": "",
                  "address": "",
                  "price_per_night": 0,
                  "total_price": 0,
                  "amenities": [],
                  "booking_url": ""
                }}
              ]
            }}
            """,
            agent=self.accommodation_agent,
            expected_output="Valid JSON accommodations"
        )

        itinerary_task = Task(
            description=f"""
            Create itinerary using tools (weather, etc).

            Destination: {destination_city}
            Days: {total_days}
            Interests: {preferences.interests}

           Return ONLY JSON:

            {{
              "daily_itinerary": [
                {{
                  "day_number": 1,
                  "date": "YYYY-MM-DD",
                  "activities": [
                    {{
                      "name": "",
                      "description": "",
                      "duration_hours": 0,
                      "cost": 0,
                      "location": "",
                      "category": ""
                    }}
                  ],
                  "meals": {{}},
                  "total_cost": 0
                }}
              ]
            }}
            """,
            agent=self.itinerary_agent,
            expected_output="Valid JSON itinerary"
        )

        # Create and run crew
        travel_crew = Crew(
            agents=[self.flight_agent,
                    self.accommodation_agent, self.itinerary_agent],
            tasks=[flight_task, accommodation_task, itinerary_task],
            process=Process.sequential,
            verbose=True,
            tracing=True
        )

        # Execute planning
        travel_crew.kickoff()

        task_outputs = {
            "flights": flight_task.output.raw,
            "accommodations": accommodation_task.output.raw,
            "itinerary": itinerary_task.output.raw
        }

        # Parse results and create TravelPlan object
        return self._create_travel_plan(
            task_outputs=task_outputs,
            departure_city=departure_city,
            destination_city=destination_city,
            start_date=start_date,
            end_date=end_date,
            total_days=total_days,
            budget=budget,
            currency=currency,
            preferences=preferences
        )

    def _create_travel_plan(self, task_outputs: Dict[str, Any], **kwargs):

        flights_data = safe_parse_json(task_outputs["flights"])
        accommodations_data = safe_parse_json(task_outputs["accommodations"])
        itinerary_data = safe_parse_json(task_outputs["itinerary"])

        plan_data = {
            "id": str(uuid.uuid4()),
            "departure_city": kwargs["departure_city"],
            "destination_city": kwargs["destination_city"],
            "start_date": kwargs["start_date"],
            "end_date": kwargs["end_date"],
            "total_days": kwargs["total_days"],
            "budget": kwargs["budget"],
            "currency": kwargs["currency"],
            "preferences": kwargs["preferences"],
            "flights": flights_data.get("flights", []),
            "accommodations": accommodations_data.get("accommodations", []),
            "daily_itinerary": itinerary_data.get("daily_itinerary", []),

            "weather_forecast": {},
            "tips": []
        }

        travel_plan = TravelPlan(**plan_data)
        travel_plan.calculate_total()

        return travel_plan.model_dump()
