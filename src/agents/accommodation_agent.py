from .base_agent import BaseTravelAgent
from crewai import Agent
from ..tools.booking_tool import BookingComTool
# from ..tools.maps_tool import MapsTool

class AccommodationAgent(BaseTravelAgent):
    """Agent specialized in accommodation search using Groq"""
    
    def __init__(self, model: str = "llama-70b", temperature: float = 0.7):
        super().__init__(model=model, temperature=temperature)
        self.booking_tool = BookingComTool()
        # self.maps_tool = MapsTool()
        # self.tools = [self.booking_tool, self.maps_tool]
        self.tools = [self.booking_tool]


    
    def create(self) -> Agent:
        return self.create_agent(
            role="Accommodation Specialist",
            goal="Find the perfect place to stay that matches budget, preferences, and location needs",
            backstory="""You are a hospitality expert who knows how to find the ideal 
            accommodation for any traveler. You consider factors like location, amenities, 
            reviews, and value for money. You understand different accommodation types 
            and can match them perfectly to traveler preferences and budget constraints."""
        )