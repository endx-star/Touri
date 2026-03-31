# src/tools/currency_tool.py

from crewai.tools import BaseTool
from typing import Dict, Any, Type
import requests
import os
import json
from pydantic import BaseModel, Field


class CurrencyConverterInput(BaseModel):
    amount: float = Field(..., description="The amount to convert")
    from_currency: str = Field(..., description="Source currency code (e.g. 'USD')")
    to_currency: str = Field(..., description="Target currency code (e.g. 'EUR')")


class CurrencyConverterTool(BaseTool):
    name: str = "Currency Converter"
    description: str = "Converts an amount from one currency to another using live exchange rates."
    args_schema: Type[BaseModel] = CurrencyConverterInput

    def _run(self, amount: float, from_currency: str, to_currency: str) -> str:
        api_key = os.getenv('EXCHANGE_RATE_API_KEY')

        if not api_key:
            return json.dumps({
                "success": False,
                "error": "EXCHANGE_RATE_API_KEY not configured"
            })

        try:
            url = f"https://v6.exchangerate-api.com/v6/{api_key}/pair/{from_currency}/{to_currency}/{amount}"
            data = requests.get(url).json()

            return json.dumps({
                "success": True,
                "data": {
                    "converted_amount": data.get("conversion_result"),
                    "rate": data.get("conversion_rate")
                }
            })

        except Exception as e:
            return json.dumps({
                "success": False,
                "error": str(e)
            })
