from pydantic import BaseModel, Field, field_validator
from typing import List, Optional, Dict, Any
from datetime import datetime, date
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
    dietary_restrictions: List[str] = Field(default_factory=list)
    accessibility_needs: List[str] = Field(default_factory=list)
    preferred_activities: List[str] = Field(default_factory=list)
    
    @field_validator('interests', pre=True, always=True)
    def validate_interests(cls, v):
        if v is None:
            return []
        return v

class Activity(BaseModel):
    name: str
    description: str
    duration_hours: float
    cost: float
    location: str
    category: str
    booking_url: Optional[str] = None
    rating: Optional[float] = None
    latitude: Optional[float] = None
    longitude: Optional[float] = None

class DailyItinerary(BaseModel):
    day_number: int
    date: str
    activities: List[Activity]
    accommodation: Optional[str] = None
    meals: Dict[str, str] = Field(default_factory=dict)
    notes: List[str] = Field(default_factory=list)
    total_cost: float = 0.0
    
    def calculate_cost(self):
        self.total_cost = sum(activity.cost for activity in self.activities)

class FlightOption(BaseModel):
    airline: str
    flight_number: str
    departure_time: str
    arrival_time: str
    duration: str
    price: float
    stops: int
    layover_cities: List[str] = Field(default_factory=list)
    booking_url: Optional[str] = None

class AccommodationOption(BaseModel):
    name: str
    type: str
    address: str
    rating: float
    price_per_night: float
    total_price: float
    amenities: List[str]
    distance_to_center_km: float
    booking_url: Optional[str] = None
    images: List[str] = Field(default_factory=list)

class TravelPlan(BaseModel):
    id: str
    departure_city: str
    destination_city: str
    start_date: str
    end_date: str
    total_days: int
    budget: float
    currency: str
    preferences: TravelPreferences
    flights: List[FlightOption]
    accommodations: List[AccommodationOption]
    daily_itinerary: List[DailyItinerary]
    total_cost: float = 0.0
    weather_forecast: Dict[str, Any] = Field(default_factory=dict)
    tips: List[str] = Field(default_factory=list)
    
    def calculate_total(self):
        flight_cost = sum(f.price for f in self.flights)
        accommodation_cost = sum(a.total_price for a in self.accommodations)
        activities_cost = sum(day.total_cost for day in self.daily_itinerary)
        self.total_cost = flight_cost + accommodation_cost + activities_cost
        return self.total_cost
    
    def budget_summary(self) -> Dict[str, float]:
        return {
            "flights": sum(f.price for f in self.flights),
            "accommodation": sum(a.total_price for a in self.accommodations),
            "activities": sum(day.total_cost for day in self.daily_itinerary),
            "total": self.total_cost
        }