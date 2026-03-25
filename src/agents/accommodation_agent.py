from crewai import Agent
from ..tools.booking_tool import BookingComTool

class AccommodationAgent:
    """Agent specialized in accommodation search"""
    
    def __init__(self):
        self.booking_tool = BookingComTool()    
    def create(self) -> Agent:
        return Agent(
            role="Accommodation Specialist",
            goal="Find the perfect place to stay that matches budget, preferences, and location needs",
            backstory="""You are a hospitality expert who knows how to find the ideal 
            accommodation for any traveler. You consider factors like location, amenities, 
            reviews, and value for money. You understand different accommodation types 
            and can match them perfectly to traveler preferences and budget constraints.""",
            tools=[self.booking_tool, self.maps_tool],
            verbose=True,
            allow_delegation=True,
            max_iter=3
        )