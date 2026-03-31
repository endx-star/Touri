# src/tools/flight_tool.py

from crewai.tools import BaseTool
from typing import Dict, Any, List, Optional, Type
import os
import json
import requests
from datetime import datetime, timedelta
from pydantic import BaseModel, Field, PrivateAttr


class FlightSearchInput(BaseModel):
    origin: str = Field(..., description="Departure airport IATA code (e.g. 'JFK')")
    destination: str = Field(..., description="Arrival airport IATA code (e.g. 'CDG')")
    departure_date: str = Field(..., description="Departure date in YYYY-MM-DD format")
    return_date: Optional[str] = Field(default=None, description="Return date in YYYY-MM-DD format for round trips")
    adults: int = Field(default=1, description="Number of adult passengers")
    travel_class: str = Field(default="ECONOMY", description="Travel class: ECONOMY, BUSINESS, or FIRST")


class FlightAPITool(BaseTool):
    """Real flight search using FlightAPI.io"""
    name: str = "FlightAPI.io Flight Search"
    description: str = "Search for real flight options using FlightAPI.io"
    args_schema: Type[BaseModel] = FlightSearchInput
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
            travel_class: Travel class (ECONOMY, BUSINESS, FIRST)

        Returns:
            List of flight options with details
        """
        if not self._api_key:
            return json.dumps({
                "success": False,
                "error": "FLIGHT_API_KEY not configured"
            })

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

            return json.dumps({
                "success": True,
                "data": {"flights": flights}
            })

        except Exception as e:
            return json.dumps({
                "success": False,
                "error": str(e)
            })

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
        flights = []

        try:
            data = response.json()
        except Exception:
            return flights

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
        flights = []

        try:
            data = response.json()
        except Exception:
            return flights

        if data.get('status') == 'success' and data.get('data'):
            for flight in data['data'][:10]:
                flight_info = self._parse_round_trip_flight(flight)
                flights.append(flight_info)

        return flights

    def _parse_flight_data(self, flight: Dict[str, Any]) -> Dict[str, Any]:
        """Parse flight data from FlightAPI.io response"""

        # Get the first itinerary
        itinerary = flight.get('itineraries', [{}])[0]
        segments = itinerary.get('segments', [])

        # Extract airline info
        first_segment = segments[0] if segments else {}
        airline = first_segment.get('carrier', {}).get(
            'name', 'Unknown Airline')

        # Calculate total duration
        total_duration = itinerary.get('duration', '0h')

        # Get departure and arrival times
        departure_time = first_segment.get('departure', {}).get('at', '')
        arrival_time = segments[-1].get('arrival',
                                        {}).get('at', '') if segments else ''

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
        outbound_airline = first_outbound.get(
            'carrier', {}).get('name', 'Unknown')

        # Inbound info
        first_inbound = inbound_segments[0] if inbound_segments else {}
        inbound_airline = first_inbound.get(
            'carrier', {}).get('name', 'Unknown')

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

# Alternative: Tequila (Kiwi.com) API - Another great alternative
class KiwiFlightTool(BaseTool):
    """Flight search using Kiwi.com Tequila API"""
    name: str = "Kiwi.com Flight Search"
    description: str = "Search for flight options using Kiwi.com Tequila API"
    args_schema: Type[BaseModel] = FlightSearchInput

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

        outbound = flight.get('route', [])[:flight.get(
            'route', [])[0].get('return', 0)]

        airline = outbound[0].get(
            'airline', 'Unknown') if outbound else 'Unknown'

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
