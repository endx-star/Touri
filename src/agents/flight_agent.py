from .base_agent import BaseTravelAgent
from crewai import Agent
from ..tools.flight_tool import FlightAPITool

class FlightAgent(BaseTravelAgent):
    """Agent specialized in flight search using Groq"""
    
    def __init__(self, model: str = "llama-70b", temperature: float = 0.7):
        super().__init__(model=model, temperature=temperature)
        self.flight_tool = FlightAPITool()
        self.tools = [self.flight_tool]
    
    def create(self) -> Agent:
        return self.create_agent(
            role="Flight Specialist",
            goal="Find the best flight options balancing price, duration, and convenience",
            backstory="""You are an expert flight analyst with deep knowledge of airline 
            routes, pricing patterns, and booking strategies. You understand how to find 
            the best deals while considering factors like layovers, travel time, and airline 
            quality. You always consider multiple airlines and booking platforms to ensure 
            the best value for the traveler."""
        )