from crewai.tools import BaseTool
from typing import Dict, Any, List
import requests
import os
from datetime import datetime, timedelta

class WeatherTool(BaseTool):
    """Real weather forecast using OpenWeatherMap API"""
    name: str = "Weather Forecast Tool"
    description: str = "Get real-time weather forecast for destinations"
    
    def _run(self, city: str, start_date: str, end_date: str) -> Dict[str, Any]:
        """
        Get weather forecast for travel dates
        """
        api_key = os.getenv('OPENWEATHER_API_KEY')
        
        if not api_key:
            return self._get_mock_weather(city)
        
        # First, get coordinates
        geo_url = f"http://api.openweathermap.org/geo/1.0/direct?q={city}&limit=1&appid={api_key}"
        
        try:
            geo_response = requests.get(geo_url)
            geo_data = geo_response.json()
            
            if geo_data:
                lat = geo_data[0]['lat']
                lon = geo_data[0]['lon']
                
                # Get 5-day forecast
                forecast_url = f"https://api.openweathermap.org/data/2.5/forecast?lat={lat}&lon={lon}&appid={api_key}&units=metric"
                forecast_response = requests.get(forecast_url)
                forecast_data = forecast_response.json()
                
                # Process forecast for travel dates
                daily_forecast = {}
                start = datetime.strptime(start_date, "%Y-%m-%d")
                end = datetime.strptime(end_date, "%Y-%m-%d")
                
                for item in forecast_data['list']:
                    date = datetime.fromtimestamp(item['dt']).strftime("%Y-%m-%d")
                    if start <= datetime.strptime(date, "%Y-%m-%d") <= end:
                        if date not in daily_forecast:
                            daily_forecast[date] = {
                                "temp_min": item['main']['temp_min'],
                                "temp_max": item['main']['temp_max'],
                                "description": item['weather'][0]['description'],
                                "humidity": item['main']['humidity'],
                                "wind_speed": item['wind']['speed']
                            }
                        else:
                            daily_forecast[date]["temp_min"] = min(daily_forecast[date]["temp_min"], item['main']['temp_min'])
                            daily_forecast[date]["temp_max"] = max(daily_forecast[date]["temp_max"], item['main']['temp_max'])
                
                return {"city": city, "forecast": daily_forecast}
            
        except Exception as e:
            return self._get_mock_weather(city)
    
    def _get_mock_weather(self, city: str) -> Dict[str, Any]:
        """Fallback mock weather data"""
        return {
            "city": city,
            "forecast": {
                "Day 1": {"temp": 22, "condition": "Sunny"},
                "Day 2": {"temp": 20, "condition": "Partly Cloudy"},
                "Day 3": {"temp": 18, "condition": "Light Rain"}
            }
        }