# src/tools/booking_tool.py

import json
from datetime import datetime
from crewai.tools import BaseTool
from typing import Dict, Any, List, Optional, Type
from pydantic import BaseModel, Field
import requests
import os


class BookingComInput(BaseModel):
    """Input schema for BookingComTool."""
    city: str = Field(...,
                      description="The city to search for (e.g., 'Paris', 'Tokyo').")
    check_in: str = Field(...,
                          description="Check-in date in YYYY-MM-DD format.")
    check_out: str = Field(...,
                           description="Check-out date in YYYY-MM-DD format.")
    price_min: Optional[int] = Field(
        default=0, description="Minimum price per night in USD.")
    price_max: Optional[int] = Field(
        default=500, description="Maximum price per night in USD.")
    rooms: int = Field(default=1, description="Number of rooms required.")


class BookingComTool(BaseTool):
    name: str = "Booking.com Hotel Search"
    description: str = "Search for hotels and accommodations using Booking.com API."
    args_schema: Type[BaseModel] = BookingComInput

    def _run(self, city: str, check_in: str, check_out: str,
             price_min: int = 0, price_max: int = 500, rooms: int = 1) -> str:
        api_key = os.getenv('RAPIDAPI_KEY')

        if not api_key:
            return json.dumps({"success": False, "error": "RAPIDAPI_KEY not configured"})

        headers = {
            "X-RapidAPI-Key": api_key,
            "X-RapidAPI-Host": "booking-com.p.rapidapi.com"
        }

        try:
            # Step 1: resolve city name to dest_id
            loc_resp = requests.get(
                "https://booking-com.p.rapidapi.com/v1/hotels/locations",
                headers=headers,
                params={"name": city, "locale": "en-gb"},
                timeout=10
            )
            locations = loc_resp.json()
            if not locations:
                return json.dumps({"success": False, "error": f"No location found for '{city}'"})

            dest_id = locations[0].get('dest_id')
            dest_type = locations[0].get('dest_type', 'city')

            # Step 2: search hotels
            search_resp = requests.get(
                "https://booking-com.p.rapidapi.com/v1/hotels/search",
                headers=headers,
                params={
                    "dest_id": dest_id,
                    "dest_type": dest_type,
                    "checkin_date": check_in,
                    "checkout_date": check_out,
                    "adults_number": 2,
                    "room_number": rooms,
                    "currency": "USD",
                    "locale": "en-gb",
                    "order_by": "popularity",
                    "filter_by_currency": "USD",
                    "price_min": price_min,
                    "price_max": price_max,
                    "page_number": 0,
                    "units": "metric"
                },
                timeout=15
            )
            data = search_resp.json()
            nights = self._days_between(check_in, check_out) or 1

            accommodations = []
            for hotel in data.get('result', [])[:5]:
                price_per_night = hotel.get('price_breakdown', {}).get('gross_price') or hotel.get('min_total_price') or 0
                accommodations.append({
                    "name": hotel.get('hotel_name', 'Unknown'),
                    "type": hotel.get('accommodation_type_name', 'Hotel'),
                    "address": hotel.get('address', ''),
                    "rating": float(hotel.get('review_score') or 0),
                    "price_per_night": round(float(price_per_night), 2),
                    "total_price": round(float(price_per_night) * nights, 2),
                    "amenities": [f.get('name', '') for f in hotel.get('hotel_facilities_filtered', [])[:5]],
                    "booking_url": hotel.get('url', '')
                })

            return json.dumps({"success": True, "data": {"accommodations": accommodations}})

        except Exception as e:
            return json.dumps({"success": False, "error": str(e)})

    def _days_between(self, check_in: str, check_out: str) -> int:
        from datetime import datetime
        d1 = datetime.strptime(check_in, "%Y-%m-%d")
        d2 = datetime.strptime(check_out, "%Y-%m-%d")
        return (d2 - d1).days
