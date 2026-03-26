from .base_agent import BaseTravelAgent
from crewai import Agent
from ..tools.weather_tool import WeatherTool
from ..tools.currency_tool import CurrencyConverterTool
# from ..tools.maps_tool import MapsTool

class ItineraryAgent(BaseTravelAgent):
    """Agent specialized in creating day-by-day plans using Gemini"""
    
    def __init__(self, use_gemini: bool = True, model: str="flash"):
        super().__init__(use_gemini=use_gemini, model=model)
        self.weather_tool = WeatherTool()
        self.currency_tool = CurrencyConverterTool()
        # self.maps_tool = MapsTool()
                    # self.tools = [self.weather_tool, self.currency_tool, self.maps_tool]
        self.tools = [self.weather_tool, self.currency_tool]
    def create(self) -> Agent:
        return self.create_agent(
            role="Itinerary Planner",
            goal="Create optimized, realistic day-by-day travel plans that maximize experiences",
            backstory="""You are a master itinerary planner with expertise in creating 
            seamless travel experiences. You understand how to balance must-see attractions 
            with hidden gems, consider travel times between locations, and account for 
            opening hours and seasonal factors. You create plans that are both exciting 
            and achievable."""
        )