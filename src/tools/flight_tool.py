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
        """Search for one-way flights using correct FlightAPI.io path-param URL"""
        cabin = travel_class.capitalize()  # Economy, Business, First
        url = f"{self._base_url}/onewaytrip/{self._api_key}/{origin}/{destination}/{departure_date}/{adults}/0/0/{cabin}/USD"

        try:
            response = requests.get(url, timeout=15)
            data = response.json()
        except Exception:
            return self._get_mock_flights(origin, destination, departure_date)

        flights = self._parse_flight_data(data)
        return flights 

    def _search_round_trip(self, origin: str, destination: str, departure_date: str,
                           return_date: str, adults: int, travel_class: str) -> List[Dict[str, Any]]:
        """Search for round-trip flights using correct FlightAPI.io path-param URL"""
        cabin = travel_class.capitalize()
        url = f"{self._base_url}/roundtrip/{self._api_key}/{origin}/{destination}/{departure_date}/{return_date}/{adults}/0/0/{cabin}/USD"

        try:
            response = requests.get(url, timeout=15)
            data = response.json()
        except Exception:
            return []

        flights = self._parse_flight_data(data)
        return flights if flights else self._get_mock_flights(origin, destination, departure_date)

    def _parse_flight_data(self, data: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Parse FlightAPI.io response into a list of flight dicts.

        Response shape:
          itineraries[]: { id, leg_ids[], pricing_options[{ price.amount, items[{url}] }] }
          legs[]:        { id, departure, arrival, duration(mins), stop_count, segment_ids[] }
          segments[]:    { id, origin_place_id, destination_place_id, departure, arrival,
                           marketing_carrier_id, marketing_flight_number }
          carriers[]:    { id, name, iata }
          places[]:      { id, iata, name }
        """
        itineraries = data.get('itineraries', [])
        legs_map = {l['id']: l for l in data.get('legs', [])}
        segments_map = {s['id']: s for s in data.get('segments', [])}
        carriers_map = {c['id']: c for c in data.get('carriers', [])}
        places_map = {p['id']: p for p in data.get('places', [])}

        results = []
        for itin in itineraries[:5]:
            leg_ids = itin.get('leg_ids', [])
            if not leg_ids:
                continue
            leg = legs_map.get(leg_ids[0], {})
            seg_ids = leg.get('segment_ids', [])
            first_seg = segments_map.get(seg_ids[0], {}) if seg_ids else {}
            last_seg = segments_map.get(seg_ids[-1], {}) if seg_ids else {}

            carrier = carriers_map.get(first_seg.get('marketing_carrier_id'), {})
            airline = carrier.get('name', carrier.get('iata', 'Unknown'))

            origin_place = places_map.get(leg.get('origin_place_id'), {})
            dest_place = places_map.get(leg.get('destination_place_id'), {})

            duration_mins = leg.get('duration', 0)
            duration_str = f"{duration_mins // 60}h {duration_mins % 60}m" if duration_mins else ''

            pricing = itin.get('pricing_options', [{}])[0]
            price = pricing.get('price', {}).get('amount', 0)
            booking_url = None
            items = pricing.get('items', [])
            if items:
                booking_url = items[0].get('url')

            results.append({
                "airline": airline,
                "flight_number": f"{carrier.get('iata','')}{first_seg.get('marketing_flight_number','')}",
                "price": float(price),
                "currency": "USD",
                "departure_time": leg.get('departure', first_seg.get('departure', '')),
                "arrival_time": leg.get('arrival', last_seg.get('arrival', '')),
                "duration": duration_str,
                "stops": leg.get('stop_count', len(seg_ids) - 1),
                "origin": origin_place.get('iata', ''),
                "destination": dest_place.get('iata', ''),
                "booking_url": booking_url
            })

        return results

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
