# src/crew/travel_crew.py

from crewai import Crew, Process, Task
from typing import Dict, Any
import uuid
import time
import litellm
from datetime import datetime, timedelta
from ..agents.flight_agent import FlightAgent
from ..agents.accommodation_agent import AccommodationAgent
from ..agents.itinerary_agent import ItineraryAgent
from ..models.travel_model import TravelPlan
import os
import logging
import json

logger = logging.getLogger(__name__)

# Configure LiteLLM to retry on rate limits with backoff
litellm.num_retries = 6
litellm.request_timeout = 120


def safe_parse_json(text: str):
    try:
        if not text or not text.strip():
            logger.warning("safe_parse_json received empty text")
            return {}
        text = text.strip()

        # Strip markdown code blocks
        if text.startswith("```"):
            text = text.split("```")[1]
            if text.startswith("json"):
                text = text[4:]
            text = text.strip()

        # Find the first complete balanced JSON object or array
        for start_char, end_char in [('{', '}'), ('[', ']')]:
            start = text.find(start_char)
            if start == -1:
                continue
            depth = 0
            in_string = False
            escape = False
            for i, ch in enumerate(text[start:], start):
                if escape:
                    escape = False
                    continue
                if ch == '\\' and in_string:
                    escape = True
                    continue
                if ch == '"':
                    in_string = not in_string
                    continue
                if in_string:
                    continue
                if ch == start_char:
                    depth += 1
                elif ch == end_char:
                    depth -= 1
                    if depth == 0:
                        return json.loads(text[start:i+1])
        return {}
    except Exception:
        logger.error(f"JSON parsing failed for text: {repr(text[:200])}", exc_info=True)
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
            description=f"""Search for flights: {departure_city} to {destination_city}, {start_date} to {end_date}, {preferences.flight_class}, budget {budget * 0.3:.0f} {currency}.
Use your flight search tool. Return ONLY this JSON with the best single flight option:
{{"flights": [{{"airline": "", "flight_number": "", "departure_time": "", "arrival_time": "", "duration": "", "price": 0, "stops": 0, "layover_cities": [], "booking_url": ""}}]}}""",
            agent=self.flight_agent,
            expected_output="Valid JSON with flights array containing one flight"
        )
        accommodation_task = Task(
            description=f"""Search for hotels in {destination_city}, check-in {start_date}, check-out {end_date}, {preferences.accommodation_preference}, budget {budget * 0.35:.0f} {currency}.
Use your hotel search tool. Return ONLY this JSON with the best single accommodation option:
{{"accommodations": [{{"name": "", "type": "", "address": "", "rating": 0, "price_per_night": 0, "total_price": 0, "amenities": [], "booking_url": ""}}]}}""",
            agent=self.accommodation_agent,
            expected_output="Valid JSON with accommodations array containing one hotel"
        )
        itinerary_task = Task(
            description=f"""Create a {total_days}-day itinerary for {destination_city}. Interests: {preferences.interests}.
Trip starts on {start_date}. Each day's date must start from {start_date} and increment by 1 day.
Use weather tool if available. Return ONLY this JSON:
{{"daily_itinerary": [{{"day_number": 1, "date": "{start_date}", "activities": [{{"name": "", "description": "", "duration_hours": 0, "cost": 0, "location": "", "category": ""}}], "meals": {{}}, "total_cost": 0}}]}}""",
            agent=self.itinerary_agent,
            expected_output="Valid JSON with daily_itinerary array"
        )

        # Run tasks sequentially with pauses to avoid TPM rate limits
        for task, label in [
            (flight_task, "flights"),
            (accommodation_task, "accommodations"),
            (itinerary_task, "itinerary")
        ]:
            mini_crew = Crew(
                agents=[task.agent],
                tasks=[task],
                process=Process.sequential,
                verbose=False,
            )
            self._kickoff_with_retry(mini_crew, label)
            time.sleep(12)  # pause between tasks to let TPM window reset

        task_outputs = {
            "flights": flight_task.output.raw if flight_task.output else "",
            "accommodations": accommodation_task.output.raw if accommodation_task.output else "",
            "itinerary": itinerary_task.output.raw if itinerary_task.output else ""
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

    def _kickoff_with_retry(self, crew: Crew, label: str, max_attempts: int = 5):
        """Kickoff a crew with exponential backoff on rate limit errors."""
        for attempt in range(max_attempts):
            try:
                crew.kickoff()
                return
            except Exception as e:
                if "rate_limit_exceeded" in str(e) or "RateLimitError" in type(e).__name__:
                    wait = 15 * (2 ** attempt)  # 15, 30, 60, 120, 240s
                    logger.warning(f"[{label}] Rate limit hit, waiting {wait}s (attempt {attempt + 1}/{max_attempts})")
                    time.sleep(wait)
                    if attempt == max_attempts - 1:
                        raise
                else:
                    raise

    def _create_travel_plan(self, task_outputs: Dict[str, Any], **kwargs):

        flights_data = safe_parse_json(task_outputs["flights"])
        accommodations_data = safe_parse_json(task_outputs["accommodations"])
        itinerary_data = safe_parse_json(task_outputs["itinerary"])

        # Fetch weather forecast directly
        weather_forecast = {}
        try:
            from ..tools.weather_tool import WeatherTool
            weather_result = safe_parse_json(
                WeatherTool()._run(
                    city=kwargs["destination_city"],
                    start_date=kwargs["start_date"],
                    end_date=kwargs["end_date"]
                )
            )
            if weather_result.get("success"):
                weather_forecast = weather_result.get("data", {})
        except Exception:
            logger.warning("Weather fetch failed, skipping forecast")

        # Extract tips from itinerary data or use defaults
        tips = itinerary_data.get("tips", [
            f"Best time to visit {kwargs['destination_city']} — check local events for your dates.",
            "Book popular attractions in advance to avoid queues.",
            "Keep a copy of your travel documents in cloud storage.",
            "Notify your bank before travelling internationally.",
        ])

        # Ensure itinerary dates match actual trip dates
        itinerary = itinerary_data.get("daily_itinerary", [])
        trip_start = datetime.strptime(kwargs["start_date"], "%Y-%m-%d")
        for day in itinerary:
            day_num = day.get("day_number", 1)
            day["date"] = (trip_start + timedelta(days=day_num - 1)).strftime("%Y-%m-%d")

        # Convert prices to user's selected currency if not USD
        currency = kwargs["currency"]
        if currency != "USD":
            try:
                from ..tools.currency_tool import CurrencyConverterTool
                converter = CurrencyConverterTool()
                rate_result = safe_parse_json(converter._run(amount=1, from_currency="USD", to_currency=currency))
                rate = rate_result.get("data", {}).get("rate", 1.0) if rate_result.get("success") else 1.0

                for flight in flights_data.get("flights", []):
                    flight["price"] = round(flight.get("price", 0) * rate, 2)

                for acc in accommodations_data.get("accommodations", []):
                    acc["price_per_night"] = round(acc.get("price_per_night", 0) * rate, 2)
                    acc["total_price"] = round(acc.get("total_price", 0) * rate, 2)

                for day in itinerary:
                    for activity in day.get("activities", []):
                        activity["cost"] = round(activity.get("cost", 0) * rate, 2)
                    day["total_cost"] = round(day.get("total_cost", 0) * rate, 2)

                logger.info(f"Converted prices from USD to {currency} at rate {rate}")
            except Exception:
                logger.warning("Currency conversion failed, keeping USD prices")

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
            "daily_itinerary": itinerary,
            "weather_forecast": weather_forecast,
            "tips": tips
        }

        travel_plan = TravelPlan(**plan_data)
        travel_plan.calculate_total()

        return travel_plan.model_dump()
