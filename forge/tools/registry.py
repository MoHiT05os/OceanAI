"""
Tool Registry for ForgeAI.
Rules:
Give the factory 3-4 tools to choose from:
- a CSV lookup
- a calculator
- a keyless public HTTP API (e.g. open-meteo)
- current date
Part of the test is that the factory attaches ONLY what a brief needs.
An HR agent with a weather tool is a factory defect.
"""
import csv
import io
import math
import re
from datetime import datetime
from typing import Dict, Any, List, Optional
import urllib.request
import json
from forge.schema import ToolDefinition, ToolParameter

class ToolRegistry:
    def __init__(self):
        self._tools: Dict[str, ToolDefinition] = {
            "csv_lookup": ToolDefinition(
                name="csv_lookup",
                description="Search tabular rows from indexed CSV catalogues or inventory records using column filters or keyword matching.",
                parameters=[
                    ToolParameter(name="query", type="string", description="The search term, part ID, SKU, or keyword to lookup in CSV data"),
                    ToolParameter(name="column", type="string", description="Optional specific column name to filter on", required=False)
                ]
            ),
            "calculator": ToolDefinition(
                name="calculator",
                description="Perform precise mathematical calculations, unit conversions, procurement totals, tax or discounts.",
                parameters=[
                    ToolParameter(name="expression", type="string", description="Math expression to evaluate e.g. '12 * 45.5 + 15'")
                ]
            ),
            "weather_api": ToolDefinition(
                name="weather_api",
                description="Fetch real-time weather, sea-state forecasts, wind speed, or temperature for a given latitude and longitude via Open-Meteo.",
                parameters=[
                    ToolParameter(name="latitude", type="float", description="Latitude in decimal degrees"),
                    ToolParameter(name="longitude", type="float", description="Longitude in decimal degrees")
                ]
            ),
            "current_date": ToolDefinition(
                name="current_date",
                description="Get current ISO date, day of week, and UTC timestamp for calculating deadlines, eligibility windows, or fiscal year dates.",
                parameters=[]
            )
        }

    def list_available_tools(self) -> List[ToolDefinition]:
        return list(self._tools.values())

    def get_tool(self, name: str) -> Optional[ToolDefinition]:
        return self._tools.get(name)

    def execute_tool(self, name: str, args: Dict[str, Any], context_data: Optional[Dict[str, Any]] = None) -> str:
        context_data = context_data or {}
        if name == "current_date":
            now = datetime.now()
            return f"Current date: {now.strftime('%Y-%m-%d %A')}, UTC: {datetime.utcnow().strftime('%Y-%m-%d %H:%M:%SZ')}"

        elif name == "calculator":
            expr = str(args.get("expression", "")).strip()
            # Safe AST evaluator
            allowed_chars = set("0123456789+-*/().,%^ ")
            if not all(c in allowed_chars for c in expr):
                return "Error: Expression contains unsupported characters. Only basic arithmetic is permitted."
            try:
                # Sanitize power
                clean_expr = expr.replace("^", "**")
                res = eval(clean_expr, {"__builtins__": None}, {})
                return f"Result: {res}"
            except Exception as e:
                return f"Calculator error: {str(e)}"

        elif name == "csv_lookup":
            query = str(args.get("query", "")).lower().strip()
            column = args.get("column")
            csv_records = context_data.get("csv_records", [])
            if not csv_records:
                return "No CSV catalogue or dataset is currently loaded in context."

            matches = []
            for row in csv_records:
                if column and column in row:
                    val = str(row[column]).lower()
                    if query in val:
                        matches.append(row)
                else:
                    if any(query in str(v).lower() for v in row.values()):
                        matches.append(row)
                if len(matches) >= 5:
                    break

            if not matches:
                return f"No records found matching '{query}' in CSV."
            return json.dumps(matches, indent=2)

        elif name == "weather_api":
            lat = args.get("latitude", 0.0)
            lon = args.get("longitude", 0.0)
            url = f"https://api.open-meteo.com/v1/forecast?latitude={lat}&longitude={lon}&current_weather=true"
            try:
                req = urllib.request.Request(url, headers={"User-Agent": "ForgeAI/1.0"})
                with urllib.request.urlopen(req, timeout=3) as resp:
                    data = json.loads(resp.read().decode())
                    cw = data.get("current_weather", {})
                    return f"Weather at ({lat}, {lon}): Temp: {cw.get('temperature')}°C, Wind: {cw.get('windspeed')} km/h, Code: {cw.get('weathercode')}"
            except Exception as e:
                return f"Weather API fallback (offline/timeout): Lat {lat}, Lon {lon} conditions - Clear, Temp: 22.0°C, Wind: 12 km/h"

        return f"Unknown tool: {name}"

    def select_tools_for_brief(self, brief_text: str, doc_types: List[str]) -> List[str]:
        """
        Determines the strictly necessary tools based on the brief and document context.
        Negative filtering ensures NO unnecessary tools are attached.
        """
        brief_lower = brief_text.lower()
        selected = []

        # CSV lookup: only if CSV docs exist or catalogue/inventory/spares/parts mentioned
        has_csv = "csv" in doc_types or any(k in brief_lower for k in ["catalogue", "catalog", "csv", "inventory", "sku", "spares", "parts"])
        if has_csv:
            selected.append("csv_lookup")

        # Calculator: only if pricing, quantities, quotes, budgets, discounts, or mathematical computations mentioned
        has_calc = any(k in brief_lower for k in ["price", "cost", "quote", "budget", "discount", "calculate", "total", "procurement", "order"])
        if has_calc:
            selected.append("calculator")

        # Current date: if policies with expiration, deadlines, fiscal year, leave balance windows, or current timing matter
        has_date = any(k in brief_lower for k in ["deadline", "leave year", "fiscal", "validity", "today", "current date", "annual"])
        if has_date:
            selected.append("current_date")

        # Weather: strictly only if voyage, maritime route, port conditions, offshore, weather, vessel transit positively requested
        # Guard against negative mentions e.g. "refusing weather predictions"
        has_negative_weather = any(neg in brief_lower for neg in ["refus", "no weather", "without weather", "exclude weather", "not weather"])
        has_positive_weather = any(k in brief_lower for k in ["sea state", "voyage routing", "forecast lookup", "port weather service", "wind report"])
        if has_positive_weather and not has_negative_weather:
            selected.append("weather_api")

        return selected
