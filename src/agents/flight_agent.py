from crewai import Agent
from ..tools.flight_tool import FlightAPITool  # Changed import

class FlightAgent:
    """Agent specialized in flight search and optimization"""
    
    def __init__(self):
        # Use FlightAPI.io tool instead of Amadeus
        self.flight_tool = FlightAPITool()
    
    def create(self) -> Agent:
        return Agent(
            role="Flight Specialist",
            goal="Find the best flight options balancing price, duration, and convenience",
            backstory="""You are an expert flight analyst with deep knowledge of airline 
            routes, pricing patterns, and booking strategies. You understand how to find 
            the best deals while considering factors like layovers, travel time, and airline 
            quality. You always consider multiple airlines and booking platforms to ensure 
            the best value for the traveler.""",
            tools=[self.flight_tool],
            verbose=True,
            allow_delegation=True,
            max_iter=3
        )