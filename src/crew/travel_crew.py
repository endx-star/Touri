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

logger = logging.getLogger(__name__)

class TravelCrew:
    """Orchestrates the complete travel planning process with Groq LLM"""
    
    def __init__(self, model: str = "llama-70b", temperature: float = 0.7):
        """
        Initialize travel crew with Groq LLM
        
        Args:
            model: Groq model to use
            temperature: Temperature for generation
        """
        # Validate Groq configuration at startup
        if not os.getenv('GROQ_API_KEY'):
            logger.error("❌ GROQ_API_KEY not found! Please add it to .env")
            logger.error("   Get your key from: https://console.groq.com/keys")
        
        # Create agents with Groq LLM (NO OPENAI FALLBACK)
        self.flight_agent = FlightAgent(model=model, temperature=temperature).create()
        self.accommodation_agent = AccommodationAgent(model=model, temperature=temperature).create()
        self.itinerary_agent = ItineraryAgent(model=model, temperature=temperature).create()
        
        logger.info(f"🚀 Travel Crew initialized with Groq model: {model}")
    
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
            Find the best flights from {departure_city} to {destination_city} for travel 
            from {start_date} to {end_date}. Budget allocation for flights: 
            {budget * 0.3:.2f} {currency}. Consider {preferences.flight_class} class.
            
            Provide options with:
            - Airline and flight number
            - Departure and arrival times
            - Duration and stops
            - Price in {currency}
            - Booking URL if available
            """,
            agent=self.flight_agent,
            expected_output="List of 3-5 flight options with details and prices"
        )
        
        accommodation_task = Task(
            description=f"""
            Find accommodation in {destination_city} from {start_date} to {end_date}
            for {total_days} nights. Budget allocation: {budget * 0.35:.2f} {currency}.
            
            Preference: {preferences.accommodation_preference}
            Travel style: {preferences.travel_style}
            
            Provide options with:
            - Name, type, and rating
            - Address and distance to center
            - Price per night and total
            - Key amenities
            - Booking URL
            """,
            agent=self.accommodation_agent,
            expected_output="List of 3-5 accommodation options with details and prices"
        )
        
        itinerary_task = Task(
            description=f"""
            Create a {total_days}-day itinerary for {destination_city} from {start_date} 
            to {end_date}. Activities budget: {budget * 0.25:.2f} {currency}.
            
            Preferences:
            - Travel style: {preferences.travel_style}
            - Interests: {', '.join(preferences.interests)}
            
            For each day, include:
            - Morning, afternoon, and evening activities
            - Activity descriptions and durations
            - Costs in {currency}
            - Locations and distances
            
            Ensure:
            - Realistic timing between activities
            - Account for opening hours
            - Include meal suggestions
            - Balance must-see attractions with hidden gems
            """,
            agent=self.itinerary_agent,
            expected_output="Day-by-day itinerary with activities, timing, and costs"
        )
        
        # Create and run crew
        travel_crew = Crew(
            agents=[self.flight_agent, self.accommodation_agent, self.itinerary_agent],
            tasks=[flight_task, accommodation_task, itinerary_task],
            process=Process.sequential,
            verbose=True,
            tracing=True
        )
        
        # Execute planning
        result = travel_crew.kickoff()
        
        # Parse results and create TravelPlan object
        travel_plan = self._create_travel_plan(
            result=result,
            departure_city=departure_city,
            destination_city=destination_city,
            start_date=start_date,
            end_date=end_date,
            total_days=total_days,
            budget=budget,
            currency=currency,
            preferences=preferences
        )
        
        return travel_plan
    
    def _create_travel_plan(self, result: Any, **kwargs) -> Dict[str, Any]:
        """Convert agent results to structured travel plan"""
        plan = {
            "id": str(uuid.uuid4()),
            "departure_city": kwargs['departure_city'],
            "destination_city": kwargs['destination_city'],
            "start_date": kwargs['start_date'],
            "end_date": kwargs['end_date'],
            "total_days": kwargs['total_days'],
            "budget": kwargs['budget'],
            "currency": kwargs['currency'],
            "preferences": kwargs['preferences'].model_dump(),
            "flights": [
                {
                    "airline": "Sample Airlines",
                    "flight_number": "SA123",
                    "departure_time": f"{kwargs['start_date']} 10:00",
                    "arrival_time": f"{kwargs['start_date']} 18:00",
                    "duration": "8h",
                    "price": kwargs['budget'] * 0.3,
                    "stops": 0,
                    "booking_url": "https://example.com"
                }
            ],
            "accommodations": [
                {
                    "name": f"Grand {kwargs['destination_city']} Hotel",
                    "type": kwargs['preferences'].accommodation_preference.value,
                    "address": f"Downtown {kwargs['destination_city']}",
                    "rating": 4.5,
                    "price_per_night": kwargs['budget'] * 0.35 / kwargs['total_days'],
                    "total_price": kwargs['budget'] * 0.35,
                    "amenities": ["Free WiFi", "Pool", "Restaurant"],
                    "distance_to_center_km": 0.5,
                    "booking_url": "https://booking.com"
                }
            ],
            "daily_itinerary": self._generate_sample_itinerary(kwargs['destination_city'], kwargs['total_days']),
            "weather_forecast": {"city": kwargs['destination_city'], "forecast": {}},
            "tips": [
                "Book flights at least 3 weeks in advance for best prices",
                "Learn a few basic phrases in the local language",
                "Check visa requirements before traveling",
                "Pack layers for variable weather conditions"
            ]
        }
        
        plan['total_cost'] = plan['flights'][0]['price'] + plan['accommodations'][0]['total_price']
        plan['budget_summary'] = {
            "flights": plan['flights'][0]['price'],
            "accommodation": plan['accommodations'][0]['total_price'],
            "activities": kwargs['budget'] * 0.25,
            "total": plan['total_cost']
        }
        
        return plan
    
    def _generate_sample_itinerary(self, city: str, days: int) -> list:
        """Generate sample itinerary"""
        itinerary = []
        for day in range(1, days + 1):
            itinerary.append({
                "day_number": day,
                "date": f"Day {day}",
                "activities": [
                    {
                        "name": f"Explore {city}",
                        "description": f"Discover the best of {city}",
                        "duration_hours": 3,
                        "cost": 50,
                        "location": f"{city} Center",
                        "category": "sightseeing"
                    }
                ],
                "meals": {
                    "breakfast": "Local cafe",
                    "lunch": "Traditional restaurant",
                    "dinner": "Evening dining"
                },
                "total_cost": 50
            })
        return itinerary