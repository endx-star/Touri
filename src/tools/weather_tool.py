# src/tools/weather_tool.py

from crewai.tools import BaseTool
from typing import Dict, Any, List, Type
import requests
import os
import json
from datetime import datetime, timedelta
from pydantic import BaseModel, Field


class WeatherInput(BaseModel):
    city: str = Field(..., description="City name to get weather forecast for")
    start_date: str = Field(..., description="Start date in YYYY-MM-DD format")
    end_date: str = Field(..., description="End date in YYYY-MM-DD format")


class WeatherTool(BaseTool):
    """Real weather forecast using OpenWeatherMap API"""
    name: str = "Weather Forecast Tool"
    description: str = "Get real-time weather forecast for destinations"
    args_schema: Type[BaseModel] = WeatherInput

    def _run(self, city: str, start_date: str, end_date: str) -> Dict[str, Any]:
        """
        Get weather forecast for travel dates
        """
        api_key = os.getenv('OPENWEATHER_API_KEY')

        if not api_key:
            return json.dumps({
                "success": False,
                "error": "OPENWEATHER_API_KEY not configured"
            })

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
                    date = datetime.fromtimestamp(
                        item['dt']).strftime("%Y-%m-%d")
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
                            daily_forecast[date]["temp_min"] = min(
                                daily_forecast[date]["temp_min"], item['main']['temp_min'])
                            daily_forecast[date]["temp_max"] = max(
                                daily_forecast[date]["temp_max"], item['main']['temp_max'])

                return json.dumps({
                    "success": True,
                    "data": {
                        "city": city,
                        "forecast": daily_forecast
                    }
                })

        except Exception as e:
            return json.dumps({
                "success": False,
                "error": str(e)
            })
