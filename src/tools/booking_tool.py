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
            return json.dumps({
                "success": False,
                "error": "RAPIDAPI_KEY not configured"
            })

        url = "https://booking-com.p.rapidapi.com/v1/hotels/search"

        querystring = {
            "city": city,
            "checkin_date": check_in,
            "checkout_date": check_out,
            "room_number": rooms,
            "currency_code": "USD"
        }

        headers = {
            "X-RapidAPI-Key": api_key,
            "X-RapidAPI-Host": "booking-com.p.rapidapi.com"
        }

        try:
            response = requests.get(url, headers=headers, params=querystring)
            data = response.json()

            nights = self._days_between(check_in, check_out)

            accommodations = []
            for hotel in data.get('result', [])[:5]:
                price = hotel.get('min_total_price', 0)

                accommodations.append({
                    "name": hotel.get('hotel_name'),
                    "type": hotel.get('hotel_type'),
                    "address": hotel.get('address'),
                    "price_per_night": price,
                    "total_price": price * nights,
                    "amenities": hotel.get('hotel_facilities', [])[:5],
                    "booking_url": hotel.get('url')
                })

            return json.dumps({
                "success": True,
                "data": {"accommodations": accommodations}
            })

        except Exception as e:
            return json.dumps({
                "success": False,
                "error": str(e)
            })

    def _days_between(self, check_in: str, check_out: str) -> int:
        from datetime import datetime
        d1 = datetime.strptime(check_in, "%Y-%m-%d")
        d2 = datetime.strptime(check_out, "%Y-%m-%d")
        return (d2 - d1).days
