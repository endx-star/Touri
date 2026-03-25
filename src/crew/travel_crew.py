from crewai import Crew, Process, Task
from typing import Dict, Any, List
import uuid
from datetime import datetime
from ..agents.flight_agent import FlightAgent
from ..agents.accommodation_agent import AccommodationAgent
from ..agents.itinerary_agent import ItineraryAgent
from ..models.travel_model import TravelPlan, DailyItinerary, Activity

class TravelCrew:
    """Orchestrates the complete travel planning process"""
    
    def __init__(self):
        self.flight_agent = FlightAgent().create()
        self.accommodation_agent = AccommodationAgent().create()
        self.itinerary_agent = ItineraryAgent().create()
    
    def plan_trip(self, departure_city: str, destination_city: str,
                  start_date: str, end_date: str, budget: float,
                  currency: str, preferences: Any) -> Dict[str, Any]:
        """
        Orchestrate the multi-agent travel planning
        """
        
        # Calculate total days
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
            - Pace: {preferences.pace}
            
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
            verbose=True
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
        
        # This would parse the agent outputs
        # For now, create a structured plan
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
                    "airline": "Delta Airlines",
                    "flight_number": "DL123",
                    "departure_time": f"{kwargs['start_date']} 10:00",
                    "arrival_time": f"{kwargs['start_date']} 18:00",
                    "duration": "8h",
                    "price": kwargs['budget'] * 0.3,
                    "stops": 0,
                    "booking_url": "https://delta.com"
                }
            ],
            "accommodations": [
                {
                    "name": f"Grand {kwargs['destination_city']} Hotel",
                    "type": kwargs['preferences'].accommodation_preference,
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
            "weather_forecast": {
                "city": kwargs['destination_city'],
                "forecast": {}
            },
            "tips": [
                "Book flights at least 3 weeks in advance for best prices",
                f"Learn a few basic phrases in the local language",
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
    
    def _generate_sample_itinerary(self, city: str, days: int) -> List[Dict]:
        """Generate sample itinerary"""
        itinerary = []
        
        activities = {
            "morning": [
                {"name": f"Breakfast at Local Cafe", "desc": "Start your day with authentic local cuisine", "cost": 15},
                {"name": f"{city} City Tour", "desc": "Explore the main landmarks", "cost": 50},
                {"name": f"{city} Museum Visit", "desc": "Discover local art and history", "cost": 25}
            ],
            "afternoon": [
                {"name": "Lunch at Traditional Restaurant", "desc": "Sample local specialties", "cost": 30},
                {"name": "Shopping District", "desc": "Explore local markets", "cost": 0},
                {"name": "Park Visit", "desc": "Relax in beautiful gardens", "cost": 0}
            ],
            "evening": [
                {"name": "Dinner Experience", "desc": "Enjoy local cuisine", "cost": 40},
                {"name": "Cultural Show", "desc": "Evening entertainment", "cost": 35},
                {"name": "Night Walk", "desc": "See the city illuminated", "cost": 0}
            ]
        }
        
        for day in range(1, days + 1):
            day_activities = []
            for period, period_activities in activities.items():
                activity = period_activities[day % len(period_activities)]
                day_activities.append(
                    Activity(
                        name=activity["name"],
                        description=activity["desc"],
                        duration_hours=2.0,
                        cost=activity["cost"],
                        location=f"{city} Center",
                        category="tourist"
                    )
                )
            
            itinerary.append({
                "day_number": day,
                "date": f"Day {day}",
                "activities": [act.model_dump() for act in day_activities],
                "meals": {
                    "breakfast": "Local cafe",
                    "lunch": "Traditional restaurant",
                    "dinner": "Evening dining spot"
                },
                "total_cost": sum(act.cost for act in day_activities)
            })
        
        return itinerary