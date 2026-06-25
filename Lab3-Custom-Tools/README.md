# Lab 3: Add Custom Tools via Azure Functions

## Objective

Deploy an Azure Function App that exposes custom API endpoints, then connect these as tools to your Foundry agent using the **Function Tool** (function calling) and **MCP** (Model Context Protocol) patterns.

---

## Architecture for This Lab

```
┌─────────────────────────────────────────────────────────────┐
│                    Foundry Agent                              │
│                                                              │
│  Tools:                                                      │
│  ┌─────────────────┐  ┌─────────────────┐                  │
│  │ Function Tool    │  │ MCP Server Tool │                  │
│  │ (inline calls)   │  │ (remote calls)  │                  │
│  └────────┬────────┘  └────────┬────────┘                  │
└───────────┼────────────────────┼────────────────────────────┘
            │                    │
            ▼                    ▼
┌─────────────────────────────────────────────────────────────┐
│              Azure Function App (Python)                      │
│                                                              │
│  /api/get-weather         - Get weather for a city           │
│  /api/get-stock-price     - Get stock price info             │
│  /api/calculate-loan      - Calculate loan payments          │
│  /runtime/webhooks/mcp    - MCP endpoint (auto-exposed)      │
│                                                              │
└─────────────────────────────────────────────────────────────┘
```

---

## Understanding Custom Tools

Microsoft Foundry supports multiple ways to add custom tools:

| Method | When to Use | Complexity |
|--------|-------------|------------|
| **Function Tool** (function calling) | Agent calls YOUR code that runs in-process | Low |
| **Azure Functions (MCP)** | Reusable tools, shared across agents, deployed separately | Medium |
| **Azure Functions (Queue-based)** | Async/long-running operations | High |
| **OpenAPI Spec** | Existing HTTP APIs with OpenAPI documentation | Medium |

In this lab, we'll implement both **Function Tool** (Step 1-2) and **Azure Functions as MCP** (Step 3-4).

---

## Step 1: Function Tool (In-Process Function Calling)

The simplest custom tool pattern - you define Python functions that the agent can call directly.

Create `agent_with_functions.py`:

```python
"""
Lab 3 - Step 1: Agent with Function Tool (in-process function calling)
"""
import os
import json
from datetime import datetime
from dotenv import load_dotenv
from azure.ai.projects import AIProjectClient
from azure.ai.agents.models import FunctionTool, ToolSet, RequiredFunctionToolCall
from azure.identity import DefaultAzureCredential

load_dotenv()

# ============================================================
# Define your custom functions (business logic)
# ============================================================

def get_weather(city: str) -> dict:
    """Simulate getting weather for a city."""
    # In production, this would call a real weather API
    weather_data = {
        "Seattle": {"temp": 58, "condition": "Cloudy", "humidity": 75},
        "New York": {"temp": 72, "condition": "Sunny", "humidity": 45},
        "London": {"temp": 55, "condition": "Rainy", "humidity": 85},
        "Tokyo": {"temp": 80, "condition": "Clear", "humidity": 60},
    }
    data = weather_data.get(city, {"temp": 65, "condition": "Unknown", "humidity": 50})
    return {"city": city, **data, "unit": "fahrenheit"}


def calculate_loan_payment(principal: float, annual_rate: float, years: int) -> dict:
    """Calculate monthly loan payment using standard amortization formula."""
    monthly_rate = annual_rate / 100 / 12
    num_payments = years * 12
    
    if monthly_rate == 0:
        monthly_payment = principal / num_payments
    else:
        monthly_payment = principal * (monthly_rate * (1 + monthly_rate)**num_payments) / \
                         ((1 + monthly_rate)**num_payments - 1)
    
    total_paid = monthly_payment * num_payments
    total_interest = total_paid - principal
    
    return {
        "monthly_payment": round(monthly_payment, 2),
        "total_paid": round(total_paid, 2),
        "total_interest": round(total_interest, 2),
        "principal": principal,
        "annual_rate": annual_rate,
        "years": years,
    }


def get_current_time(timezone: str = "UTC") -> dict:
    """Get the current date and time."""
    now = datetime.now()
    return {
        "datetime": now.isoformat(),
        "timezone": timezone,
        "formatted": now.strftime("%B %d, %Y at %I:%M %p"),
    }


# Map function names to implementations
AVAILABLE_FUNCTIONS = {
    "get_weather": get_weather,
    "calculate_loan_payment": calculate_loan_payment,
    "get_current_time": get_current_time,
}

# ============================================================
# Define function schemas for the agent
# ============================================================

function_definitions = [
    {
        "type": "function",
        "function": {
            "name": "get_weather",
            "description": "Get the current weather for a specified city",
            "parameters": {
                "type": "object",
                "properties": {
                    "city": {
                        "type": "string",
                        "description": "The city name (e.g., Seattle, New York, London)",
                    }
                },
                "required": ["city"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "calculate_loan_payment",
            "description": "Calculate monthly loan payment based on principal, annual interest rate, and loan term",
            "parameters": {
                "type": "object",
                "properties": {
                    "principal": {
                        "type": "number",
                        "description": "The loan amount in dollars",
                    },
                    "annual_rate": {
                        "type": "number",
                        "description": "Annual interest rate as a percentage (e.g., 5.5 for 5.5%)",
                    },
                    "years": {
                        "type": "integer",
                        "description": "Loan term in years",
                    },
                },
                "required": ["principal", "annual_rate", "years"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_current_time",
            "description": "Get the current date and time",
            "parameters": {
                "type": "object",
                "properties": {
                    "timezone": {
                        "type": "string",
                        "description": "Timezone (default: UTC)",
                    }
                },
                "required": [],
            },
        },
    },
]

# ============================================================
# Create agent and handle function calls
# ============================================================

project_client = AIProjectClient(
    endpoint=os.getenv("PROJECT_ENDPOINT"),
    credential=DefaultAzureCredential(),
)

with project_client:
    # Create the function tool
    functions = FunctionTool(functions=function_definitions)

    # Create agent with function tools
    agent = project_client.agents.create_agent(
        model=os.getenv("MODEL_DEPLOYMENT_NAME"),
        name="tool-agent",
        instructions="""You are a helpful assistant with access to tools.
        Use the available tools to help users with:
        - Weather information for cities
        - Loan payment calculations
        - Current date and time
        
        Always use the tools when relevant. Present results clearly.""",
        tools=functions.definitions,
    )
    print(f"✅ Created agent with function tools: {agent.id}")

    # Create thread and ask a question that requires tool use
    thread = project_client.agents.threads.create()

    project_client.agents.messages.create(
        thread_id=thread.id,
        role="user",
        content="What's the weather in Seattle? Also, if I take a $300,000 loan at 6.5% for 30 years, what would my monthly payment be?",
    )

    # Create a run (don't auto-process - we need to handle tool calls)
    run = project_client.agents.runs.create(
        thread_id=thread.id,
        agent_id=agent.id,
    )

    # Poll and handle tool calls
    import time
    while True:
        run = project_client.agents.runs.get(thread_id=thread.id, run_id=run.id)
        
        if run.status == "completed":
            break
        elif run.status == "failed":
            print(f"❌ Run failed: {run.last_error}")
            break
        elif run.status == "requires_action":
            # Handle tool calls
            tool_calls = run.required_action.submit_tool_outputs.tool_calls
            tool_outputs = []
            
            for tool_call in tool_calls:
                if isinstance(tool_call, RequiredFunctionToolCall):
                    function_name = tool_call.function.name
                    arguments = json.loads(tool_call.function.arguments)
                    
                    print(f"  🔧 Calling: {function_name}({arguments})")
                    
                    # Execute the function
                    func = AVAILABLE_FUNCTIONS.get(function_name)
                    if func:
                        result = func(**arguments)
                        tool_outputs.append({
                            "tool_call_id": tool_call.id,
                            "output": json.dumps(result),
                        })
            
            # Submit tool outputs back to the agent
            project_client.agents.runs.submit_tool_outputs(
                thread_id=thread.id,
                run_id=run.id,
                tool_outputs=tool_outputs,
            )
        else:
            time.sleep(0.5)

    # Display the response
    if run.status == "completed":
        messages = project_client.agents.messages.list(thread_id=thread.id)
        for msg in messages:
            if msg.role == "assistant":
                for content in msg.content:
                    if hasattr(content, 'text'):
                        print(f"\n🤖 Agent Response:\n{content.text.value}")
                break

    # Clean up
    project_client.agents.delete_agent(agent.id)
    print("\n🧹 Cleaned up.")
```

Run it:
```bash
python agent_with_functions.py
```

---

## Step 2: Deploy Azure Function App

Now let's deploy these tools as an Azure Function App that can be shared across multiple agents.

### Create the Function App project structure:

```
function-app/
├── host.json
├── requirements.txt
├── function_app.py
└── local.settings.json
```

Create `function-app/host.json`:

```json
{
  "version": "2.0",
  "logging": {
    "applicationInsights": {
      "samplingSettings": {
        "isEnabled": true,
        "excludedTypes": "Request"
      }
    }
  },
  "extensionBundle": {
    "id": "Microsoft.Azure.Functions.ExtensionBundle",
    "version": "[4.*, 5.0.0)"
  }
}
```

Create `function-app/requirements.txt`:

```
azure-functions
```

Create `function-app/local.settings.json`:

```json
{
  "IsEncrypted": false,
  "Values": {
    "AzureWebJobsStorage": "UseDevelopmentStorage=true",
    "FUNCTIONS_WORKER_RUNTIME": "python"
  }
}
```

Create `function-app/function_app.py`:

```python
"""
Lab 3 - Azure Function App with custom tools for Foundry agents.
Exposes HTTP endpoints that agents can call via MCP or OpenAPI.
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

    # Simulated weather data (replace with real API in production)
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

    # Simulated stock data (replace with real API in production)
    stock_data = {
        "MSFT": {"price": 425.50, "change": 2.35, "change_pct": 0.56, "volume": "28.5M", "market_cap": "3.16T"},
        "AAPL": {"price": 195.20, "change": -1.10, "change_pct": -0.56, "volume": "45.2M", "market_cap": "3.01T"},
        "GOOGL": {"price": 178.80, "change": 3.20, "change_pct": 1.82, "volume": "22.1M", "market_cap": "2.21T"},
        "AMZN": {"price": 198.50, "change": 1.75, "change_pct": 0.89, "volume": "35.8M", "market_cap": "2.07T"},
    }

    data = stock_data.get(
        symbol,
        {"price": 0, "change": 0, "change_pct": 0, "volume": "N/A", "market_cap": "N/A"},
    )

    if data["price"] == 0:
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

    principal = float(req.params.get("principal", 0)) or body.get("principal", 0)
    annual_rate = float(req.params.get("annual_rate", 0)) or body.get("annual_rate", 0)
    years = int(req.params.get("years", 0)) or body.get("years", 0)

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
```

---

## Step 3: Deploy the Function App to Azure

```bash
cd function-app

# Create the Function App in Azure
az functionapp create \
  --resource-group rg-foundry-lab \
  --consumption-plan-location eastus2 \
  --runtime python \
  --runtime-version 3.11 \
  --functions-version 4 \
  --name foundry-lab-tools \
  --storage-account foundrylabstorage \
  --os-type Linux

# Deploy the code
func azure functionapp publish foundry-lab-tools

# Get the function URLs
func azure functionapp list-functions foundry-lab-tools --show-keys
```

Update your `.env`:
```
FUNCTION_APP_URL=https://foundry-lab-tools.azurewebsites.net
```

---

## Step 4: Connect Function App as MCP Server to Agent

To use Azure Functions as an MCP server with your Foundry agent, the function app needs the MCP extension. Here's how to configure it:

### Option A: Add MCP tools via the Foundry Portal

1. Go to [ai.azure.com](https://ai.azure.com) → your project → **Agents**
2. Select your agent → **Add Tools**
3. Choose **MCP Server**
4. Enter the MCP endpoint: `https://foundry-lab-tools.azurewebsites.net/runtime/webhooks/mcp`
5. Configure authentication (Function key or Managed Identity)

### Option B: Use OpenAPI Spec with Agent SDK

Create `agent_with_custom_tools.py`:

```python
"""
Lab 3 - Step 4: Agent connected to Azure Function App tools via OpenAPI
"""
import os
import json
import requests
from dotenv import load_dotenv
from azure.ai.projects import AIProjectClient
from azure.ai.agents.models import FunctionTool, RequiredFunctionToolCall
from azure.identity import DefaultAzureCredential

load_dotenv()

FUNCTION_APP_URL = os.getenv("FUNCTION_APP_URL", "https://foundry-lab-tools.azurewebsites.net")
FUNCTION_KEY = os.getenv("FUNCTION_APP_KEY", "")  # Get from Azure portal

# ============================================================
# Functions that call the deployed Azure Function App
# ============================================================

def call_get_weather(city: str) -> dict:
    """Call the deployed GetWeather function."""
    url = f"{FUNCTION_APP_URL}/api/get-weather"
    params = {"city": city}
    if FUNCTION_KEY:
        params["code"] = FUNCTION_KEY
    response = requests.get(url, params=params, timeout=10)
    return response.json()


def call_get_stock_price(symbol: str) -> dict:
    """Call the deployed GetStockPrice function."""
    url = f"{FUNCTION_APP_URL}/api/get-stock-price"
    params = {"symbol": symbol}
    if FUNCTION_KEY:
        params["code"] = FUNCTION_KEY
    response = requests.get(url, params=params, timeout=10)
    return response.json()


def call_calculate_loan(principal: float, annual_rate: float, years: int) -> dict:
    """Call the deployed CalculateLoan function."""
    url = f"{FUNCTION_APP_URL}/api/calculate-loan"
    payload = {"principal": principal, "annual_rate": annual_rate, "years": years}
    params = {}
    if FUNCTION_KEY:
        params["code"] = FUNCTION_KEY
    response = requests.post(url, json=payload, params=params, timeout=10)
    return response.json()


AVAILABLE_FUNCTIONS = {
    "get_weather": call_get_weather,
    "get_stock_price": call_get_stock_price,
    "calculate_loan": call_calculate_loan,
}

# ============================================================
# Function definitions for the agent
# ============================================================

function_definitions = [
    {
        "type": "function",
        "function": {
            "name": "get_weather",
            "description": "Get current weather information for a city. Available cities include Seattle, New York, London, Tokyo, Sydney.",
            "parameters": {
                "type": "object",
                "properties": {
                    "city": {"type": "string", "description": "City name"}
                },
                "required": ["city"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_stock_price",
            "description": "Get current stock price and market data for a ticker symbol. Available: MSFT, AAPL, GOOGL, AMZN.",
            "parameters": {
                "type": "object",
                "properties": {
                    "symbol": {"type": "string", "description": "Stock ticker symbol (e.g., MSFT)"}
                },
                "required": ["symbol"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "calculate_loan",
            "description": "Calculate monthly payment for a fixed-rate loan",
            "parameters": {
                "type": "object",
                "properties": {
                    "principal": {"type": "number", "description": "Loan amount in dollars"},
                    "annual_rate": {"type": "number", "description": "Annual interest rate (percentage)"},
                    "years": {"type": "integer", "description": "Loan term in years"},
                },
                "required": ["principal", "annual_rate", "years"],
            },
        },
    },
]

# ============================================================
# Create and run agent
# ============================================================

project_client = AIProjectClient(
    endpoint=os.getenv("PROJECT_ENDPOINT"),
    credential=DefaultAzureCredential(),
)

with project_client:
    functions = FunctionTool(functions=function_definitions)

    agent = project_client.agents.create_agent(
        model=os.getenv("MODEL_DEPLOYMENT_NAME"),
        name="tools-agent",
        instructions="""You are a helpful assistant with access to external tools:
        - Weather data for major cities
        - Stock market information  
        - Loan payment calculator
        
        Use these tools proactively when they can help answer the user's question.
        Present data clearly and provide insights.""",
        tools=functions.definitions,
    )
    print(f"✅ Agent with external tools: {agent.id}")

    thread = project_client.agents.threads.create()

    # Interactive loop
    questions = [
        "What's the weather like in Tokyo and how is MSFT stock doing today?",
        "I want to buy a $500,000 house with 20% down payment. What would my monthly mortgage be at 7% for 30 years?",
    ]

    for question in questions:
        print(f"\n🧑 User: {question}")
        
        project_client.agents.messages.create(
            thread_id=thread.id,
            role="user",
            content=question,
        )

        run = project_client.agents.runs.create(
            thread_id=thread.id,
            agent_id=agent.id,
        )

        # Handle tool calls
        import time
        while True:
            run = project_client.agents.runs.get(thread_id=thread.id, run_id=run.id)
            
            if run.status == "completed":
                break
            elif run.status == "failed":
                print(f"  ❌ Failed: {run.last_error}")
                break
            elif run.status == "requires_action":
                tool_calls = run.required_action.submit_tool_outputs.tool_calls
                tool_outputs = []
                
                for tool_call in tool_calls:
                    if isinstance(tool_call, RequiredFunctionToolCall):
                        fn_name = tool_call.function.name
                        args = json.loads(tool_call.function.arguments)
                        print(f"  🔧 Calling {fn_name}({args})")
                        
                        func = AVAILABLE_FUNCTIONS.get(fn_name)
                        if func:
                            result = func(**args)
                            tool_outputs.append({
                                "tool_call_id": tool_call.id,
                                "output": json.dumps(result),
                            })
                
                project_client.agents.runs.submit_tool_outputs(
                    thread_id=thread.id,
                    run_id=run.id,
                    tool_outputs=tool_outputs,
                )
            else:
                time.sleep(0.5)

        # Print response
        if run.status == "completed":
            messages = project_client.agents.messages.list(thread_id=thread.id)
            for msg in messages:
                if msg.role == "assistant":
                    for content in msg.content:
                        if hasattr(content, 'text'):
                            print(f"  🤖 Agent: {content.text.value}")
                    break

    project_client.agents.delete_agent(agent.id)
    print("\n🧹 Cleaned up.")
```

---

## Step 5: Test Locally Before Deploying

You can test the Function App locally:

```bash
cd function-app

# Install Azure Functions Core Tools if not already installed
# npm install -g azure-functions-core-tools@4

# Start the function app locally
func start
```

Test endpoints:
```bash
# Test weather
curl http://localhost:7071/api/get-weather?city=Seattle

# Test stock price
curl http://localhost:7071/api/get-stock-price?symbol=MSFT

# Test loan calculator
curl -X POST http://localhost:7071/api/calculate-loan \
  -H "Content-Type: application/json" \
  -d '{"principal": 300000, "annual_rate": 6.5, "years": 30}'
```

---

## 🧪 Challenge Exercise

Extend the Function App with a new tool:
1. Add a `/api/search-employees` endpoint that searches a fake employee directory
2. Register it as a new function definition for the agent
3. Ask the agent: "Who is the engineering manager and what's their email?"

---

## ✅ Checkpoint

Before proceeding to Lab 4, ensure:

- [ ] Function Tool (in-process) works - agent calls your Python functions
- [ ] Azure Function App created with 3 endpoints
- [ ] Function App deployed to Azure
- [ ] Agent can call the deployed Function App endpoints
- [ ] You understand: Function definitions → Agent → Tool calls → Your code → Response

---

## Key Takeaways

1. **Function Tool** is the simplest pattern - define functions inline in your agent code
2. **Azure Functions** provide deployment isolation, reusability, and enterprise features
3. **MCP** is the industry standard for agent-tool communication
4. **Function definitions** tell the agent WHAT tools exist and their parameters
5. **You handle tool calls** - the agent decides WHEN to call, you execute the logic
6. **Tool composition** - agents can call multiple tools in sequence to answer complex questions

---

## Next: [Lab 4 - End-to-End Intelligent Agent →](../Lab4-End-to-End/README.md)
