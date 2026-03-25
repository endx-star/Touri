from crewai.tools import BaseTool
from typing import Dict, Any
import requests
import os

class CurrencyConverterTool(BaseTool):
    """Real-time currency conversion using ExchangeRate-API"""
    name: str = "Currency Converter"
    description: str = "Convert currencies using real-time exchange rates"
    
    def _run(self, amount: float, from_currency: str, to_currency: str) -> Dict[str, Any]:
        """
        Convert currency with live rates
        """
        api_key = os.getenv('EXCHANGE_RATE_API_KEY')
        
        if not api_key:
            # Mock conversion
            mock_rates = {
                "USD": 1.0,
                "EUR": 0.85,
                "GBP": 0.73,
                "JPY": 110.0,
                "CAD": 1.25
            }
            
            converted = amount * mock_rates.get(to_currency, 1.0) / mock_rates.get(from_currency, 1.0)
            
            return {
                "amount": amount,
                "from": from_currency,
                "to": to_currency,
                "converted_amount": round(converted, 2),
                "rate": mock_rates.get(to_currency, 1.0) / mock_rates.get(from_currency, 1.0)
            }
        
        url = f"https://v6.exchangerate-api.com/v6/{api_key}/pair/{from_currency}/{to_currency}/{amount}"
        
        try:
            response = requests.get(url)
            data = response.json()
            
            return {
                "amount": amount,
                "from": from_currency,
                "to": to_currency,
                "converted_amount": data['conversion_result'],
                "rate": data['conversion_rate']
            }
        except Exception as e:
            return {"error": str(e)}