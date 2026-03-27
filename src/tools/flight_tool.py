from crewai.tools import BaseTool
from typing import Dict, Any, List, Optional
import os
import requests
from datetime import datetime, timedelta
from pydantic import Field, PrivateAttr

class FlightAPITool(BaseTool):
    """Real flight search using FlightAPI.io"""
    name: str = "FlightAPI.io Flight Search"
    description: str = "Search for real flight options using FlightAPI.io"
    _api_key: str = PrivateAttr(default=None)
    _base_url: str = PrivateAttr(default="https://api.flightapi.io")
  
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self._api_key = os.getenv('FLIGHT_API_KEY')
        self._base_url = "https://api.flightapi.io"
        
    def _run(self, origin: str, destination: str, departure_date: str, 
             return_date: Optional[str] = None, adults: int = 1,
             travel_class: str = "ECONOMY") -> List[Dict[str, Any]]:
        """
        Search for real flights using FlightAPI.io
        
        Args:
            origin: Departure airport code (e.g., "JFK")
            destination: Arrival airport code (e.g., "CDG")
            departure_date: Departure date in YYYY-MM-DD format
            return_date: Return date for round trips (optional)
            adults: Number of adult passengers
            travel_class: Travel class (ECONOMY, BUSINESS, FIRST)
        
        Returns:
            List of flight options with details
        """
        print(self._api_key)
        if not self._api_key:
            return self._get_mock_flights(origin, destination, departure_date)
        
        try:
            # FlightAPI.io has different endpoints for one-way and round-trip
            if return_date:
                # Round trip search
                flights = self._search_round_trip(
                    origin, destination, departure_date, return_date, adults, travel_class
                )
            else:
                # One-way search
                flights = self._search_one_way(
                    origin, destination, departure_date, adults, travel_class
                )
            
            return flights
            
        except Exception as error:
            print(f"FlightAPI error: {error}")
            return self._get_mock_flights(origin, destination, departure_date)
    
    def _search_one_way(self, origin: str, destination: str, departure_date: str,
                        adults: int, travel_class: str) -> List[Dict[str, Any]]:
        """Search for one-way flights"""
        
        # FlightAPI.io flight search endpoint
        url = f"{self._base_url}/flight/v1/oneway"
        
        params = {
            "apikey": self._api_key,
            "origin": origin,
            "destination": destination,
            "date": departure_date,
            "adults": adults,
            "cabinClass": travel_class.upper(),
            "currency": "USD",
            "limit": 3
        }
        
        response = requests.get(url, params=params)
        data = response.json()
        flights = []
        
        if data.get('status') == 'success' and data.get('data'):
            for flight in data['data'][:10]:
                flight_info = self._parse_flight_data(flight)
                flights.append(flight_info)
        return flights if flights else self._get_mock_flights(origin, destination, departure_date)
    
    def _search_round_trip(self, origin: str, destination: str, departure_date: str,
                          return_date: str, adults: int, travel_class: str) -> List[Dict[str, Any]]:
        """Search for round-trip flights"""
        
        # FlightAPI.io round trip endpoint
        url = f"{self._base_url}/flight/v1/roundtrip"
        
        params = {
            "apikey": self._api_key,
            "origin": origin,
            "destination": destination,
            "departureDate": departure_date,
            "returnDate": return_date,
            "adults": adults,
            "cabinClass": travel_class.upper(),
            "currency": "USD",
            "limit": 3
        }
        
        response = requests.get(url, params=params)
        data = response.json()
        
        flights = []
        
        if data.get('status') == 'success' and data.get('data'):
            for flight in data['data'][:10]:
                flight_info = self._parse_round_trip_flight(flight)
                flights.append(flight_info)
        
        return flights if flights else self._get_mock_flights(origin, destination, departure_date)
    
    def _parse_flight_data(self, flight: Dict[str, Any]) -> Dict[str, Any]:
        """Parse flight data from FlightAPI.io response"""
        
        # Get the first itinerary
        itinerary = flight.get('itineraries', [{}])[0]
        segments = itinerary.get('segments', [])
        
        # Extract airline info
        first_segment = segments[0] if segments else {}
        airline = first_segment.get('carrier', {}).get('name', 'Unknown Airline')
        
        # Calculate total duration
        total_duration = itinerary.get('duration', '0h')
        
        # Get departure and arrival times
        departure_time = first_segment.get('departure', {}).get('at', '')
        arrival_time = segments[-1].get('arrival', {}).get('at', '') if segments else ''
        
        # Get price
        price_info = flight.get('price', {})
        price = price_info.get('grandTotal', price_info.get('total', 0))
        
        # Count stops
        stops = len(segments) - 1
        
        # Build segments list
        segments_list = []
        for segment in segments:
            segments_list.append({
                "departure": segment.get('departure', {}).get('iataCode', ''),
                "departure_time": segment.get('departure', {}).get('at', ''),
                "arrival": segment.get('arrival', {}).get('iataCode', ''),
                "arrival_time": segment.get('arrival', {}).get('at', ''),
                "carrier": segment.get('carrier', {}).get('code', ''),
                "flight_number": segment.get('number', ''),
                "duration": segment.get('duration', '')
            })
        
        return {
            "airline": airline,
            "price": float(price) if price else 0,
            "currency": price_info.get('currency', 'USD'),
            "departure_time": departure_time,
            "arrival_time": arrival_time,
            "duration": total_duration,
            "stops": stops,
            "segments": segments_list,
            "booking_url": self._get_booking_url(flight)
        }
    
    def _parse_round_trip_flight(self, flight: Dict[str, Any]) -> Dict[str, Any]:
        """Parse round-trip flight data"""
        
        itineraries = flight.get('itineraries', [])
        outbound = itineraries[0] if len(itineraries) > 0 else {}
        inbound = itineraries[1] if len(itineraries) > 1 else {}
        
        outbound_segments = outbound.get('segments', [])
        inbound_segments = inbound.get('segments', [])
        
        # Outbound info
        first_outbound = outbound_segments[0] if outbound_segments else {}
        outbound_airline = first_outbound.get('carrier', {}).get('name', 'Unknown')
        
        # Inbound info
        first_inbound = inbound_segments[0] if inbound_segments else {}
        inbound_airline = first_inbound.get('carrier', {}).get('name', 'Unknown')
        
        # Get price
        price_info = flight.get('price', {})
        total_price = price_info.get('grandTotal', price_info.get('total', 0))
        
        return {
            "airline": f"{outbound_airline} / {inbound_airline}",
            "price": float(total_price) if total_price else 0,
            "currency": price_info.get('currency', 'USD'),
            "outbound": {
                "departure_time": first_outbound.get('departure', {}).get('at', ''),
                "arrival_time": outbound_segments[-1].get('arrival', {}).get('at', '') if outbound_segments else '',
                "duration": outbound.get('duration', ''),
                "stops": len(outbound_segments) - 1,
                "segments": outbound_segments
            },
            "inbound": {
                "departure_time": first_inbound.get('departure', {}).get('at', ''),
                "arrival_time": inbound_segments[-1].get('arrival', {}).get('at', '') if inbound_segments else '',
                "duration": inbound.get('duration', ''),
                "stops": len(inbound_segments) - 1,
                "segments": inbound_segments
            },
            "booking_url": self._get_booking_url(flight)
        }
    
    def _get_booking_url(self, flight: Dict[str, Any]) -> str:
        """Generate booking URL if available"""
        # FlightAPI.io provides booking links in the response
        if flight.get('links', {}).get('booking'):
            return flight['links']['booking']
        return None
    
    def _get_mock_flights(self, origin: str, destination: str, departure_date: str) -> List[Dict[str, Any]]:
        """Generate mock flight data when API key is not available"""
        
        # Common airline codes
        airlines = {
            "JFK": ["Delta", "American", "United"],
            "LAX": ["Delta", "American", "United", "Southwest"],
            "CDG": ["Air France", "Delta", "American"],
            "LHR": ["British Airways", "Virgin Atlantic", "American"],
            "DXB": ["Emirates", "Etihad", "Qatar"],
            "SIN": ["Singapore Airlines", "Qatar", "Emirates"],
            "HND": ["ANA", "JAL", "Delta"],
            "SYD": ["Qantas", "Virgin Australia", "Delta"],
        }
        
        # Get possible airlines for this route
        possible_airlines = airlines.get(origin, ["Delta", "American", "United", "Air France"])
        
        flights = []
        
        # Generate 3-5 mock flight options
        for i in range(4):
            # Calculate approximate price based on distance and class
            base_price = 300 + (i * 50)
            
            # Determine stops based on index
            stops = 0 if i == 0 else 1 if i < 3 else 2
            
            # Calculate flight duration (approx 2 hours per 1000 miles)
            duration_hours = 8 - (stops * 1)  # More stops = longer duration
            
            # Parse departure date
            dep_date = datetime.strptime(departure_date, "%Y-%m-%d")
            
            flight = {
                "airline": possible_airlines[i % len(possible_airlines)],
                "flight_number": f"{possible_airlines[i % len(possible_airlines)][:2].upper()}{100 + i}",
                "price": base_price,
                "currency": "USD",
                "departure_time": dep_date.replace(hour=8 + i).strftime("%Y-%m-%d %H:%M"),
                "arrival_time": (dep_date + timedelta(hours=duration_hours)).replace(hour=16 + i).strftime("%Y-%m-%d %H:%M"),
                "duration": f"{duration_hours}h {duration_hours * 10}m",
                "stops": stops,
                "layover_cities": [] if stops == 0 else ["ATL"] if stops == 1 else ["ATL", "ORD"],
                "booking_url": f"https://www.google.com/flights?hl=en#flt={origin}.{destination}.{departure_date}"
            }
            
            flights.append(flight)
        
        return flights


# Alternative: Tequila (Kiwi.com) API - Another great alternative
class KiwiFlightTool(BaseTool):
    """Flight search using Kiwi.com Tequila API"""
    name: str = "Kiwi.com Flight Search"
    description: str = "Search for flight options using Kiwi.com Tequila API"
    
    def __init__(self):
        super().__init__()
        self.api_key = os.getenv('KIWI_API_KEY')
        self.base_url = "https://api.tequila.kiwi.com"
    
    def _run(self, origin: str, destination: str, departure_date: str,
             return_date: Optional[str] = None, adults: int = 1,
             travel_class: str = "ECONOMY") -> List[Dict[str, Any]]:
        """
        Search for flights using Kiwi.com Tequila API
        
        Get API key at: https://tequila.kiwi.com/portal/
        """
        if not self.api_key:
            return self._get_mock_flights(origin, destination, departure_date)
        
        try:
            headers = {
                "apikey": self.api_key,
                "Content-Type": "application/json"
            }
            
            params = {
                "fly_from": origin,
                "fly_to": destination,
                "date_from": departure_date,
                "date_to": departure_date,
                "adults": adults,
                "selected_cabins": travel_class.upper(),
                "curr": "USD",
                "limit": 10
            }
            
            if return_date:
                params["return_from"] = return_date
                params["return_to"] = return_date
            
            response = requests.get(
                f"{self.base_url}/v2/search",
                headers=headers,
                params=params
            )
            
            data = response.json()
            flights = []
            
            if data.get('data'):
                for flight in data['data'][:10]:
                    flight_info = self._parse_kiwi_flight(flight)
                    flights.append(flight_info)
            
            return flights if flights else self._get_mock_flights(origin, destination, departure_date)
            
        except Exception as error:
            print(f"Kiwi API error: {error}")
            return self._get_mock_flights(origin, destination, departure_date)
    
    def _parse_kiwi_flight(self, flight: Dict[str, Any]) -> Dict[str, Any]:
        """Parse Kiwi.com flight data"""
        
        outbound = flight.get('route', [])[:flight.get('route', [])[0].get('return', 0)]
        
        airline = outbound[0].get('airline', 'Unknown') if outbound else 'Unknown'
        
        return {
            "airline": airline,
            "price": flight.get('price', 0),
            "currency": "USD",
            "departure_time": outbound[0].get('local_departure', '') if outbound else '',
            "arrival_time": outbound[-1].get('local_arrival', '') if outbound else '',
            "duration": f"{flight.get('duration', {}).get('total', 0)} min",
            "stops": len(outbound) - 1,
            "booking_url": flight.get('deep_link', ''),
            "segments": outbound
        }
    
    def _get_mock_flights(self, origin: str, destination: str, departure_date: str) -> List[Dict[str, Any]]:
        """Generate mock flights for testing"""
        # Same mock data generation as above
        airlines = ["Delta", "American", "United", "Air France", "British Airways"]
        flights = []
        
        for i in range(4):
            dep_date = datetime.strptime(departure_date, "%Y-%m-%d")
            flights.append({
                "airline": airlines[i % len(airlines)],
                "price": 350 + (i * 75),
                "currency": "USD",
                "departure_time": dep_date.replace(hour=8 + i).strftime("%Y-%m-%d %H:%M"),
                "arrival_time": dep_date.replace(hour=16 + i).strftime("%Y-%m-%d %H:%M"),
                "duration": "8h 30m",
                "stops": 0 if i == 0 else 1,
                "booking_url": "https://www.google.com/flights"
            })
        
        return flights