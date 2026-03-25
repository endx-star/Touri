"""
Travel data models for the AI Travel Planner
"""
from pydantic import BaseModel, Field, field_validator, model_validator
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
   
    
    # Pydantic v2 field validators
    @field_validator('interests', mode='before')
    @classmethod
    def validate_interests(cls, v):
        """Validate and convert interests field"""
        if v is None:
            return []
        return v
    
    @field_validator('preferred_activities', mode='before')
    @classmethod
    def validate_preferred_activities(cls, v):
        """Validate and convert preferred activities"""
        if v is None:
            return []
        return v
    
    @field_validator('dietary_restrictions', mode='before')
    @classmethod
    def validate_dietary_restrictions(cls, v):
        """Validate and convert dietary restrictions"""
        if v is None:
            return []
        return v
    
    @field_validator('accessibility_needs', mode='before')
    @classmethod
    def validate_accessibility_needs(cls, v):
        """Validate and convert accessibility needs"""
        if v is None:
            return []
        return v
    
    @model_validator(mode='after')
    def validate_preferences(self):
        """Validate combinations of preferences"""
        # Example: If travel style is budget, ensure accommodation preference is not luxury
        if self.travel_style == TravelStyle.BUDGET and self.accommodation_preference == AccommodationPreference.RESORT:
            raise ValueError("Budget travel style cannot have resort accommodation")
        
        # If luxury travel style, ensure flight class is business or first
        if self.travel_style == TravelStyle.LUXURY and self.flight_class == FlightClass.ECONOMY:
            raise ValueError("Luxury travel style should have business or first class flights")
        
        return self

class Activity(BaseModel):
    name: str
    description: str
    duration_hours: float = Field(ge=0, le=24, description="Duration in hours (0-24)")
    cost: float = Field(ge=0, description="Cost in local currency")
    location: str
    category: str
    booking_url: Optional[str] = None
    rating: Optional[float] = Field(None, ge=0, le=5, description="Rating from 0-5")
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    
    @field_validator('duration_hours')
    @classmethod
    def validate_duration(cls, v):
        """Validate duration is within reasonable limits"""
        if v < 0:
            raise ValueError("Duration cannot be negative")
        if v > 24:
            raise ValueError("Duration cannot exceed 24 hours")
        return v
    
    @field_validator('cost')
    @classmethod
    def validate_cost(cls, v):
        """Validate cost is not negative"""
        if v < 0:
            raise ValueError("Cost cannot be negative")
        return v

class DailyItinerary(BaseModel):
    day_number: int = Field(ge=1, description="Day number starting from 1")
    date: str
    activities: List[Activity] = Field(default_factory=list)
    accommodation: Optional[str] = None
    meals: Dict[str, str] = Field(default_factory=dict)
    notes: List[str] = Field(default_factory=list)
    total_cost: float = Field(default=0.0, ge=0)
    
    def calculate_cost(self):
        """Calculate total cost for the day"""
        self.total_cost = sum(activity.cost for activity in self.activities)
        return self.total_cost
    
    @field_validator('day_number')
    @classmethod
    def validate_day_number(cls, v):
        """Validate day number is positive"""
        if v < 1:
            raise ValueError("Day number must be at least 1")
        return v
    
    @model_validator(mode='after')
    def validate_activities(self):
        """Validate that activities don't exceed reasonable daily hours"""
        total_hours = sum(activity.duration_hours for activity in self.activities)
        if total_hours > 16:
            raise ValueError(f"Total activity duration ({total_hours}h) exceeds reasonable daily limit (16h)")
        return self

class FlightOption(BaseModel):
    airline: str
    flight_number: str
    departure_time: str
    arrival_time: str
    duration: str
    price: float = Field(ge=0)
    stops: int = Field(ge=0)
    layover_cities: List[str] = Field(default_factory=list)
    booking_url: Optional[str] = None
    
    @field_validator('price')
    @classmethod
    def validate_price(cls, v):
        """Validate price is positive"""
        if v <= 0:
            raise ValueError("Price must be positive")
        return v
    
    @field_validator('stops')
    @classmethod
    def validate_stops(cls, v):
        """Validate stops is not negative"""
        if v < 0:
            raise ValueError("Stops cannot be negative")
        return v

class AccommodationOption(BaseModel):
    name: str
    type: str
    address: str
    rating: float = Field(ge=0, le=5)
    price_per_night: float = Field(ge=0)
    total_price: float = Field(ge=0)
    amenities: List[str] = Field(default_factory=list)
    distance_to_center_km: float = Field(ge=0)
    booking_url: Optional[str] = None
    images: List[str] = Field(default_factory=list)
    
    @field_validator('rating')
    @classmethod
    def validate_rating(cls, v):
        """Validate rating is between 0 and 5"""
        if v < 0 or v > 5:
            raise ValueError("Rating must be between 0 and 5")
        return v
    
    @field_validator('price_per_night', 'total_price')
    @classmethod
    def validate_prices(cls, v):
        """Validate prices are positive"""
        if v < 0:
            raise ValueError("Price cannot be negative")
        return v
    
    @model_validator(mode='after')
    def validate_price_consistency(self):
        """Validate total price is consistent with nightly price"""
        # Note: This would need number of nights to validate properly
        # This is a placeholder for more complex validation
        return self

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
            "total": self.total_cost
        }
    
    @field_validator('total_days')
    @classmethod
    def validate_total_days(cls, v):
        """Validate total days is reasonable"""
        if v < 1:
            raise ValueError("Total days must be at least 1")
        if v > 365:
            raise ValueError("Total days cannot exceed 365")
        return v
    
    @field_validator('budget')
    @classmethod
    def validate_budget(cls, v):
        """Validate budget is reasonable"""
        if v <= 0:
            raise ValueError("Budget must be positive")
        if v > 1000000:
            raise ValueError("Budget exceeds maximum limit")
        return v
    
    @field_validator('currency')
    @classmethod
    def validate_currency(cls, v):
        """Validate currency code format"""
        valid_currencies = ['USD', 'EUR', 'GBP', 'JPY', 'CAD', 'AUD', 'CHF', 'CNY', 'INR']
        if v.upper() not in valid_currencies:
            raise ValueError(f"Currency must be one of {valid_currencies}")
        return v.upper()
    
    @model_validator(mode='after')
    def validate_dates(self):
        """Validate that start date is before end date"""
        try:
            start = datetime.strptime(self.start_date, "%Y-%m-%d")
            end = datetime.strptime(self.end_date, "%Y-%m-%d")
            
            if start >= end:
                raise ValueError("Start date must be before end date")
            
            # Update total_days if it doesn't match
            calculated_days = (end - start).days
            if self.total_days != calculated_days:
                self.total_days = calculated_days
                
        except ValueError as e:
            raise ValueError(f"Date validation error: {e}")
        
        return self
    
    @model_validator(mode='after')
    def validate_budget_consistency(self):
        """Validate that total cost doesn't exceed budget"""
        total = self.calculate_total()
        if total > self.budget:
            # This is a warning, not an error - we'll allow it but note the discrepancy
            if not hasattr(self, '_budget_warning'):
                self._budget_warning = f"Total cost (${total:.2f}) exceeds budget (${self.budget:.2f})"
        return self

# Helper function to create travel plan from dict
def create_travel_plan(data: Dict[str, Any]) -> TravelPlan:
    """Create a TravelPlan instance from dictionary data"""
    return TravelPlan(**data)

# Helper function to convert travel plan to dict
def travel_plan_to_dict(plan: TravelPlan) -> Dict[str, Any]:
    """Convert TravelPlan to dictionary for JSON serialization"""
    return plan.model_dump(exclude_none=True)