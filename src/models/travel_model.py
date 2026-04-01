#src/models/travel_model.py
"""
Travel data models for the AI Travel Planner
"""
from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any
from enum import Enum

class TravelStyle(str, Enum):
    BUDGET = "budget"
    COMFORT = "comfort"
    LUXURY = "luxury"
    ADVENTURE = "adventure"
    CULTURAL = "cultural"

class AccommodationPreference(str, Enum):
    HOTEL = "hotel"
    APARTMENT = "apartment"
    HOSTEL = "hostel"
    RESORT = "resort"
    BOUTIQUE = "boutique"

class FlightClass(str, Enum):
    ECONOMY = "economy"
    PREMIUM_ECONOMY = "premium_economy"
    BUSINESS = "business"
    FIRST = "first"

class MealPlan(str, Enum):
    ROOM_ONLY = "room_only"
    BREAKFAST = "breakfast"
    HALF_BOARD = "half_board"
    FULL_BOARD = "full_board"
    ALL_INCLUSIVE = "all_inclusive"

class TravelPreferences(BaseModel):
    travel_style: TravelStyle = TravelStyle.COMFORT
    accommodation_preference: AccommodationPreference = AccommodationPreference.HOTEL
    flight_class: FlightClass = FlightClass.ECONOMY
    meal_plan: MealPlan = MealPlan.BREAKFAST
    interests: List[str] = Field(default_factory=list)
   
class Activity(BaseModel):
    name: str
    description: str
    duration_hours: float = Field(ge=0, le=24, description="Duration in hours (0-24)")
    cost: float = Field(ge=0, description="Cost in local currency")
    location: str
    category: str
    booking_url: Optional[str] = None

class DailyItinerary(BaseModel):
    day_number: int = Field(ge=1, description="Day number starting from 1")
    date: str
    activities: List[Activity] = Field(default_factory=list)
    accommodation: Optional[str] = None
    meals: Dict[str, str] = Field(default_factory=dict)
    notes: List[str] = Field(default_factory=list)
    total_cost: float = Field(default=0.0, ge=0)
    
class FlightOption(BaseModel):
    airline: str
    flight_number: str = Field(default='')
    departure_time: str
    arrival_time: str
    duration: str = Field(default='')
    price: float = Field(ge=0)
    stops: int = Field(default=0)
    layover_cities: List[str] = Field(default_factory=list)
    booking_url: Optional[str] = None
    
class AccommodationOption(BaseModel):
    name: str
    type: str
    address: str
    rating: float = Field(default=0.0, ge=0, le=10)
    price_per_night: float = Field(ge=0)
    total_price: float = Field(ge=0)
    amenities: List[str] = Field(default_factory=list)
    booking_url: Optional[str] = None
   
class TravelPlan(BaseModel):
    id: str
    departure_city: str
    destination_city: str
    start_date: str
    end_date: str
    total_days: int = Field(ge=1)
    budget: float = Field(ge=0)
    currency: str = Field(min_length=3, max_length=3)
    preferences: TravelPreferences
    flights: List[FlightOption] = Field(default_factory=list)
    accommodations: List[AccommodationOption] = Field(default_factory=list)
    daily_itinerary: List[DailyItinerary] = Field(default_factory=list)
    total_cost: float = Field(default=0.0, ge=0)
    weather_forecast: Dict[str, Any] = Field(default_factory=dict)
    tips: List[str] = Field(default_factory=list)
    
    def calculate_total(self) -> float:
        """Calculate total cost of the trip"""
        flight_cost = sum(f.price for f in self.flights)
        accommodation_cost = sum(a.total_price for a in self.accommodations)
        activities_cost = sum(day.total_cost for day in self.daily_itinerary)
        self.total_cost = flight_cost + accommodation_cost + activities_cost
        return self.total_cost
    
    def budget_summary(self) -> Dict[str, float]:
        """Generate budget summary"""
        return {
            "flights": sum(f.price for f in self.flights),
            "accommodation": sum(a.total_price for a in self.accommodations),
            "activities": sum(day.total_cost for day in self.daily_itinerary),
            "total": self.calculate_total()
        }
# Helper function to create travel plan from dict
def create_travel_plan(data: Dict[str, Any]) -> TravelPlan:
    """Create a TravelPlan instance from dictionary data"""
    return TravelPlan(**data)

# Helper function to convert travel plan to dict
def travel_plan_to_dict(plan: TravelPlan) -> Dict[str, Any]:
    """Convert TravelPlan to dictionary for JSON serialization"""
    return plan.model_dump(exclude_none=True)