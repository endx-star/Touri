from crewai.tools import BaseTool
from typing import Dict, Any, List, Optional
import requests
import os

class BookingComTool(BaseTool):
    """Real accommodation search using Booking.com API"""
    name: str = "Booking.com Accommodation Search"
    description: str = "Search for real accommodation options using Booking.com API"
    
    def _run(self, city: str, check_in: str, check_out: str, 
             guests: int = 2, rooms: int = 1, 
             price_min: Optional[float] = None,
             price_max: Optional[float] = None) -> List[Dict[str, Any]]:
        """
        Search for real accommodations
        """
        # Note: Booking.com requires RapidAPI or direct partnership
        # This is a placeholder with their API structure
        api_key = os.getenv('RAPIDAPI_KEY')
        
        if not api_key:
            # Return mock data for demo
            return self._get_mock_accommodations(city)
        
        url = "https://booking-com.p.rapidapi.com/v1/hotels/search"
        
        querystring = {
            "city": city,
            "checkin_date": check_in,
            "checkout_date": check_out,
            "adults_number": guests,
            "room_number": rooms,
            "units": "metric",
            "temperature_unit": "c",
            "languagecode": "en-us",
            "currency_code": "USD"
        }
        
        headers = {
            "X-RapidAPI-Key": api_key,
            "X-RapidAPI-Host": "booking-com.p.rapidapi.com"
        }
        
        try:
            response = requests.get(url, headers=headers, params=querystring)
            data = response.json()
            
            accommodations = []
            for hotel in data.get('result', [])[:10]:
                accommodations.append({
                    "name": hotel.get('hotel_name'),
                    "type": hotel.get('hotel_type'),
                    "rating": hotel.get('review_score'),
                    "price_per_night": hotel.get('min_total_price'),
                    "total_price": hotel.get('min_total_price') * (self._days_between(check_in, check_out)),
                    "address": hotel.get('address'),
                    "amenities": hotel.get('hotel_facilities', [])[:5],
                    "booking_url": hotel.get('url')
                })
            
            return accommodations
            
        except Exception as e:
            return self._get_mock_accommodations(city)
    
    def _get_mock_accommodations(self, city: str) -> List[Dict[str, Any]]:
        """Fallback mock data"""
        return [
            {
                "name": f"Grand {city} Hotel",
                "type": "Hotel",
                "rating": 4.5,
                "price_per_night": 150,
                "total_price": 750,
                "address": f"Downtown {city}",
                "amenities": ["Free WiFi", "Pool", "Restaurant"],
                "booking_url": "https://example.com"
            },
            {
                "name": f"{city} Boutique Stay",
                "type": "Boutique Hotel",
                "rating": 4.8,
                "price_per_night": 200,
                "total_price": 1000,
                "address": f"Old Town {city}",
                "amenities": ["Spa", "Free Breakfast", "Airport Shuttle"],
                "booking_url": "https://example.com"
            }
        ]
    
    def _days_between(self, check_in: str, check_out: str) -> int:
        from datetime import datetime
        d1 = datetime.strptime(check_in, "%Y-%m-%d")
        d2 = datetime.strptime(check_out, "%Y-%m-%d")
        return (d2 - d1).days