"""
Azure Function App - Custom Tools for Foundry Agents
Exposes HTTP endpoints that agents can call via function calling or MCP.
"""
import azure.functions as func
import json
import logging
from datetime import datetime

app = func.FunctionApp(http_auth_level=func.AuthLevel.FUNCTION)


@app.function_name(name="GetWeather")
@app.route(route="get-weather", methods=["GET", "POST"])
def get_weather(req: func.HttpRequest) -> func.HttpResponse:
    """Get weather information for a city."""
    logging.info("GetWeather function triggered")

    city = req.params.get("city")
    if not city:
        try:
            body = req.get_json()
            city = body.get("city")
        except ValueError:
            pass

    if not city:
        return func.HttpResponse(
            json.dumps({"error": "Please provide a 'city' parameter"}),
            status_code=400,
            mimetype="application/json",
        )

    weather_data = {
        "Seattle": {"temp_f": 58, "temp_c": 14, "condition": "Cloudy", "humidity": 75, "wind_mph": 12},
        "New York": {"temp_f": 72, "temp_c": 22, "condition": "Sunny", "humidity": 45, "wind_mph": 8},
        "London": {"temp_f": 55, "temp_c": 13, "condition": "Rainy", "humidity": 85, "wind_mph": 15},
        "Tokyo": {"temp_f": 80, "temp_c": 27, "condition": "Clear", "humidity": 60, "wind_mph": 5},
        "Sydney": {"temp_f": 68, "temp_c": 20, "condition": "Partly Cloudy", "humidity": 55, "wind_mph": 10},
    }

    data = weather_data.get(
        city,
        {"temp_f": 65, "temp_c": 18, "condition": "Data unavailable", "humidity": 50, "wind_mph": 0},
    )

    result = {"city": city, **data, "timestamp": datetime.utcnow().isoformat()}

    return func.HttpResponse(
        json.dumps(result),
        status_code=200,
        mimetype="application/json",
    )


@app.function_name(name="GetStockPrice")
@app.route(route="get-stock-price", methods=["GET", "POST"])
def get_stock_price(req: func.HttpRequest) -> func.HttpResponse:
    """Get stock price information for a ticker symbol."""
    logging.info("GetStockPrice function triggered")

    symbol = req.params.get("symbol")
    if not symbol:
        try:
            body = req.get_json()
            symbol = body.get("symbol")
        except ValueError:
            pass

    if not symbol:
        return func.HttpResponse(
            json.dumps({"error": "Please provide a 'symbol' parameter"}),
            status_code=400,
            mimetype="application/json",
        )

    symbol = symbol.upper()

    stock_data = {
        "MSFT": {"price": 425.50, "change": 2.35, "change_pct": 0.56, "volume": "28.5M", "market_cap": "3.16T"},
        "AAPL": {"price": 195.20, "change": -1.10, "change_pct": -0.56, "volume": "45.2M", "market_cap": "3.01T"},
        "GOOGL": {"price": 178.80, "change": 3.20, "change_pct": 1.82, "volume": "22.1M", "market_cap": "2.21T"},
        "AMZN": {"price": 198.50, "change": 1.75, "change_pct": 0.89, "volume": "35.8M", "market_cap": "2.07T"},
    }

    data = stock_data.get(symbol)
    if not data:
        return func.HttpResponse(
            json.dumps({"error": f"Stock symbol '{symbol}' not found", "available": list(stock_data.keys())}),
            status_code=404,
            mimetype="application/json",
        )

    result = {"symbol": symbol, **data, "timestamp": datetime.utcnow().isoformat()}

    return func.HttpResponse(
        json.dumps(result),
        status_code=200,
        mimetype="application/json",
    )


@app.function_name(name="CalculateLoan")
@app.route(route="calculate-loan", methods=["GET", "POST"])
def calculate_loan(req: func.HttpRequest) -> func.HttpResponse:
    """Calculate monthly loan payment."""
    logging.info("CalculateLoan function triggered")

    try:
        body = req.get_json()
    except ValueError:
        body = {}

    principal = float(req.params.get("principal", 0) or body.get("principal", 0))
    annual_rate = float(req.params.get("annual_rate", 0) or body.get("annual_rate", 0))
    years = int(req.params.get("years", 0) or body.get("years", 0))

    if not all([principal, annual_rate, years]):
        return func.HttpResponse(
            json.dumps({
                "error": "Please provide 'principal', 'annual_rate', and 'years' parameters",
                "example": {"principal": 300000, "annual_rate": 6.5, "years": 30},
            }),
            status_code=400,
            mimetype="application/json",
        )

    monthly_rate = annual_rate / 100 / 12
    num_payments = years * 12

    if monthly_rate == 0:
        monthly_payment = principal / num_payments
    else:
        monthly_payment = principal * (monthly_rate * (1 + monthly_rate)**num_payments) / \
                         ((1 + monthly_rate)**num_payments - 1)

    total_paid = monthly_payment * num_payments
    total_interest = total_paid - principal

    result = {
        "monthly_payment": round(monthly_payment, 2),
        "total_paid": round(total_paid, 2),
        "total_interest": round(total_interest, 2),
        "principal": principal,
        "annual_rate_pct": annual_rate,
        "term_years": years,
        "total_payments": num_payments,
    }

    return func.HttpResponse(
        json.dumps(result),
        status_code=200,
        mimetype="application/json",
    )
