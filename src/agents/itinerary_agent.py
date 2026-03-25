from crewai import Agent
from ..tools.weather_tool import WeatherTool
from ..tools.currency_tool import CurrencyConverterTool

class ItineraryAgent:
    """Agent specialized in creating day-by-day plans"""
    
    def __init__(self):
        self.weather_tool = WeatherTool()
        self.currency_tool = CurrencyConverterTool()
    
    def create(self) -> Agent:
        return Agent(
            role="Itinerary Planner",
            goal="Create optimized, realistic day-by-day travel plans that maximize experiences",
            backstory="""You are a master itinerary planner with expertise in creating 
            seamless travel experiences. You understand how to balance must-see attractions 
            with hidden gems, consider travel times between locations, and account for 
            opening hours and seasonal factors. You create plans that are both exciting 
            and achievable.""",
            tools=[self.weather_tool, self.currency_tool],
            verbose=True,
            allow_delegation=True,
            max_iter=4
        )