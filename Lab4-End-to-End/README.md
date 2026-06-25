# Lab 4: End-to-End Intelligent Agent

## Objective

Combine everything from Labs 1-3 into a complete, production-ready intelligent agent that can:
- Search a knowledge base (Azure AI Search)
- Call custom tools (Azure Functions)
- Maintain conversation context
- Handle multi-step reasoning

---

## Architecture: The Complete Picture

```
┌─────────────────────────────────────────────────────────────────────────┐
│                              End User                                     │
│                         (Interactive Chat)                                │
└──────────────────────────────────┬──────────────────────────────────────┘
                                   │
                                   ▼
┌─────────────────────────────────────────────────────────────────────────┐
│                    Contoso Enterprise Agent                               │
│                                                                          │
│  Model: GPT-4o                                                           │
│  Instructions: Company assistant with policies, products, tools          │
│                                                                          │
│  ┌──────────────────┐  ┌──────────────────┐  ┌──────────────────────┐  │
│  │  AI Search Tool   │  │  Function Tools  │  │  Code Interpreter    │  │
│  │  (Knowledge Base) │  │  (Custom APIs)   │  │  (Calculations)      │  │
│  └────────┬─────────┘  └────────┬─────────┘  └──────────────────────┘  │
└───────────┼──────────────────────┼──────────────────────────────────────┘
            │                      │
            ▼                      ▼
┌──────────────────────┐  ┌──────────────────────────────────────────────┐
│  Azure AI Search     │  │  Azure Function App                          │
│  ┌────────────────┐  │  │  ┌──────────┐ ┌────────────┐ ┌───────────┐ │
│  │ Leave Policy   │  │  │  │ Weather  │ │ Stock Price│ │ Loan Calc │ │
│  │ Product FAQ    │  │  │  └──────────┘ └────────────┘ └───────────┘ │
│  │ Onboarding    │  │  └──────────────────────────────────────────────┘
│  └────────────────┘  │
│         ▲            │
│         │            │
│  ┌──────┴─────────┐ │
│  │ Blob Storage   │ │
│  │ /documents     │ │
│  └────────────────┘ │
└──────────────────────┘
```

---

## Step 1: The Complete Enterprise Agent

Create `enterprise_agent.py`:

```python
"""
Lab 4 - Complete Enterprise Agent
Combines: AI Search (knowledge base) + Custom Tools (Functions) + Code Interpreter
"""
import os
import json
import time
import requests
from dotenv import load_dotenv
from azure.ai.projects import AIProjectClient
from azure.ai.agents.models import (
    FunctionTool,
    CodeInterpreterTool,
    AzureAISearchTool,
    RequiredFunctionToolCall,
)
from azure.identity import DefaultAzureCredential

load_dotenv()

# ============================================================
# Configuration
# ============================================================
PROJECT_ENDPOINT = os.getenv("PROJECT_ENDPOINT")
MODEL = os.getenv("MODEL_DEPLOYMENT_NAME", "gpt-4o")
FUNCTION_APP_URL = os.getenv("FUNCTION_APP_URL", "")
FUNCTION_KEY = os.getenv("FUNCTION_APP_KEY", "")
SEARCH_CONNECTION_ID = os.getenv("AZURE_SEARCH_CONNECTION_ID", "")
SEARCH_INDEX_NAME = os.getenv("AZURE_SEARCH_INDEX_NAME", "lab-documents-index")

# ============================================================
# Custom tool implementations (calling Azure Functions)
# ============================================================

def call_weather(city: str) -> dict:
    """Get weather from Azure Function."""
    try:
        url = f"{FUNCTION_APP_URL}/api/get-weather"
        params = {"city": city}
        if FUNCTION_KEY:
            params["code"] = FUNCTION_KEY
        resp = requests.get(url, params=params, timeout=10)
        return resp.json()
    except Exception as e:
        return {"error": str(e)}


def call_stock_price(symbol: str) -> dict:
    """Get stock price from Azure Function."""
    try:
        url = f"{FUNCTION_APP_URL}/api/get-stock-price"
        params = {"symbol": symbol}
        if FUNCTION_KEY:
            params["code"] = FUNCTION_KEY
        resp = requests.get(url, params=params, timeout=10)
        return resp.json()
    except Exception as e:
        return {"error": str(e)}


def call_loan_calculator(principal: float, annual_rate: float, years: int) -> dict:
    """Calculate loan from Azure Function."""
    try:
        url = f"{FUNCTION_APP_URL}/api/calculate-loan"
        payload = {"principal": principal, "annual_rate": annual_rate, "years": years}
        params = {}
        if FUNCTION_KEY:
            params["code"] = FUNCTION_KEY
        resp = requests.post(url, json=payload, params=params, timeout=10)
        return resp.json()
    except Exception as e:
        return {"error": str(e)}


FUNCTION_MAP = {
    "get_weather": call_weather,
    "get_stock_price": call_stock_price,
    "calculate_loan": call_loan_calculator,
}

# ============================================================
# Function definitions
# ============================================================

function_definitions = [
    {
        "type": "function",
        "function": {
            "name": "get_weather",
            "description": "Get current weather for a city",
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
            "description": "Get stock market data for a ticker symbol (MSFT, AAPL, GOOGL, AMZN)",
            "parameters": {
                "type": "object",
                "properties": {
                    "symbol": {"type": "string", "description": "Stock ticker symbol"}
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
                    "annual_rate": {"type": "number", "description": "Annual interest rate (%)"},
                    "years": {"type": "integer", "description": "Loan term in years"},
                },
                "required": ["principal", "annual_rate", "years"],
            },
        },
    },
]

# ============================================================
# Agent system prompt
# ============================================================

SYSTEM_INSTRUCTIONS = """You are the Contoso Enterprise Assistant - a knowledgeable and helpful AI agent for Contoso Technologies employees.

## Your Capabilities:
1. **Company Knowledge Base** - You can search internal documents about:
   - Company leave policies (annual, sick, parental leave, WFH)
   - Product information (Contoso Cloud Platform pricing, features, SLA)
   - Employee onboarding procedures and contacts
   
2. **Real-time Tools** - You can:
   - Check weather for any city
   - Look up stock prices (MSFT, AAPL, GOOGL, AMZN)
   - Calculate loan payments

3. **Data Analysis** - You can use Code Interpreter for calculations and analysis

## Guidelines:
- ALWAYS search the knowledge base first when asked about company policies or products
- Cite your sources when referencing company documents
- Use tools proactively when they can enhance your answer
- Be concise, professional, and accurate
- If you don't know something, say so clearly
- For sensitive HR matters, suggest they contact hr-team@contoso.com
"""

# ============================================================
# Main agent loop
# ============================================================

def handle_tool_calls(project_client, thread_id: str, run_id: str, tool_calls) -> None:
    """Process tool calls and submit outputs."""
    tool_outputs = []
    
    for tool_call in tool_calls:
        if isinstance(tool_call, RequiredFunctionToolCall):
            fn_name = tool_call.function.name
            args = json.loads(tool_call.function.arguments)
            
            print(f"    🔧 Tool call: {fn_name}({args})")
            
            func = FUNCTION_MAP.get(fn_name)
            if func:
                result = func(**args)
                tool_outputs.append({
                    "tool_call_id": tool_call.id,
                    "output": json.dumps(result),
                })
            else:
                tool_outputs.append({
                    "tool_call_id": tool_call.id,
                    "output": json.dumps({"error": f"Unknown function: {fn_name}"}),
                })
    
    if tool_outputs:
        project_client.agents.runs.submit_tool_outputs(
            thread_id=thread_id,
            run_id=run_id,
            tool_outputs=tool_outputs,
        )


def run_agent_turn(project_client, agent_id: str, thread_id: str) -> str:
    """Execute one agent turn, handling tool calls until completion."""
    run = project_client.agents.runs.create(
        thread_id=thread_id,
        agent_id=agent_id,
    )
    
    while True:
        run = project_client.agents.runs.get(thread_id=thread_id, run_id=run.id)
        
        if run.status == "completed":
            # Get latest assistant message
            messages = project_client.agents.messages.list(thread_id=thread_id)
            for msg in messages:
                if msg.role == "assistant":
                    texts = []
                    for content in msg.content:
                        if hasattr(content, 'text'):
                            texts.append(content.text.value)
                    return "\n".join(texts)
            return "[No response]"
            
        elif run.status == "failed":
            return f"[Error: {run.last_error}]"
            
        elif run.status == "requires_action":
            tool_calls = run.required_action.submit_tool_outputs.tool_calls
            handle_tool_calls(project_client, thread_id, run.id, tool_calls)
            
        else:
            time.sleep(0.5)


def main():
    print("=" * 70)
    print("  🏢 Contoso Enterprise Assistant")
    print("  Powered by Microsoft Foundry Agent Service")
    print("=" * 70)
    print()
    print("  I can help you with:")
    print("  • Company policies (leave, WFH, onboarding)")
    print("  • Product information (Contoso Cloud Platform)")
    print("  • Weather, stock prices, loan calculations")
    print()
    print("  Type 'quit' to exit.")
    print("─" * 70)

    project_client = AIProjectClient(
        endpoint=PROJECT_ENDPOINT,
        credential=DefaultAzureCredential(),
    )

    with project_client:
        # Build tools list
        tools = []
        tool_resources = {}

        # Add Function Tools
        functions = FunctionTool(functions=function_definitions)
        tools.extend(functions.definitions)

        # Add Code Interpreter
        code_interpreter = CodeInterpreterTool()
        tools.extend(code_interpreter.definitions)
        tool_resources.update(code_interpreter.resources)

        # Add AI Search (if connection is configured)
        if SEARCH_CONNECTION_ID:
            ai_search = AzureAISearchTool(
                index_connection_id=SEARCH_CONNECTION_ID,
                index_name=SEARCH_INDEX_NAME,
            )
            tools.extend(ai_search.definitions)
            tool_resources.update(ai_search.resources)
            print("  📚 Knowledge base connected (AI Search)")
        else:
            print("  ⚠️  No AI Search connection - knowledge base disabled")
            print("     Set AZURE_SEARCH_CONNECTION_ID in .env to enable")

        print()

        # Create the agent
        agent = project_client.agents.create_agent(
            model=MODEL,
            name="contoso-enterprise-assistant",
            instructions=SYSTEM_INSTRUCTIONS,
            tools=tools,
            tool_resources=tool_resources if tool_resources else None,
        )
        print(f"  ✅ Agent ready: {agent.id}")
        print()

        # Create a thread for this session
        thread = project_client.agents.threads.create()

        # Interactive chat loop
        try:
            while True:
                user_input = input("🧑 You: ").strip()
                
                if not user_input:
                    continue
                if user_input.lower() in ["quit", "exit", "q"]:
                    break

                # Send user message
                project_client.agents.messages.create(
                    thread_id=thread.id,
                    role="user",
                    content=user_input,
                )

                # Run the agent
                print("  ⏳ Thinking...")
                response = run_agent_turn(project_client, agent.id, thread.id)
                print(f"\n🤖 Assistant: {response}\n")

        except KeyboardInterrupt:
            print("\n\n  Interrupted by user.")

        # Clean up
        project_client.agents.delete_agent(agent.id)
        print("\n  🧹 Session ended. Agent cleaned up.")
        print("  👋 Goodbye!")


if __name__ == "__main__":
    main()
```

---

## Step 2: Document Upload Pipeline

Create a reusable script that customers can use to add their own documents.

Create `upload_and_index.py`:

```python
"""
Lab 4 - Document Upload & Indexing Pipeline
Upload documents to Blob Storage and index them into Azure AI Search.
Customers can use this to add their own data to the knowledge base.
"""
import os
import sys
from pathlib import Path
from dotenv import load_dotenv
from azure.identity import DefaultAzureCredential
from azure.storage.blob import BlobServiceClient
from azure.search.documents.indexes import SearchIndexClient
from azure.search.documents.indexes.models import (
    SearchIndex,
    SearchField,
    SearchFieldDataType,
    SimpleField,
    SearchableField,
    SemanticConfiguration,
    SemanticSearch,
    SemanticPrioritizedFields,
    SemanticField,
)
from azure.search.documents import SearchClient

load_dotenv()


def upload_to_blob(docs_folder: str, container_name: str = "documents") -> list[str]:
    """Upload documents from a folder to Azure Blob Storage."""
    connection_string = os.getenv("AZURE_STORAGE_CONNECTION_STRING")
    blob_service_client = BlobServiceClient.from_connection_string(connection_string)
    container_client = blob_service_client.get_container_client(container_name)
    
    # Create container if it doesn't exist
    try:
        container_client.create_container()
    except Exception:
        pass  # Already exists
    
    uploaded_files = []
    docs_path = Path(docs_folder)
    
    supported_extensions = {".txt", ".md", ".pdf", ".docx", ".csv", ".json"}
    
    for filepath in docs_path.rglob("*"):
        if filepath.is_file() and filepath.suffix.lower() in supported_extensions:
            blob_name = str(filepath.relative_to(docs_path)).replace("\\", "/")
            blob_client = container_client.get_blob_client(blob_name)
            
            with open(filepath, "rb") as data:
                blob_client.upload_blob(data, overwrite=True)
            
            uploaded_files.append(blob_name)
            print(f"  📤 Uploaded: {blob_name}")
    
    return uploaded_files


def create_or_update_index(index_name: str) -> None:
    """Create or update the search index schema."""
    search_endpoint = os.getenv("AZURE_SEARCH_ENDPOINT")
    credential = DefaultAzureCredential()
    
    index_client = SearchIndexClient(endpoint=search_endpoint, credential=credential)
    
    fields = [
        SimpleField(name="id", type=SearchFieldDataType.String, key=True, filterable=True),
        SearchableField(name="content", type=SearchFieldDataType.String, analyzer_name="en.microsoft"),
        SearchableField(name="title", type=SearchFieldDataType.String, filterable=True, sortable=True),
        SimpleField(name="source_file", type=SearchFieldDataType.String, filterable=True),
        SimpleField(name="chunk_id", type=SearchFieldDataType.Int32, filterable=True),
    ]
    
    semantic_config = SemanticConfiguration(
        name="default",
        prioritized_fields=SemanticPrioritizedFields(
            content_fields=[SemanticField(field_name="content")],
            title_field=SemanticField(field_name="title"),
        ),
    )
    
    index = SearchIndex(
        name=index_name,
        fields=fields,
        semantic_search=SemanticSearch(configurations=[semantic_config]),
    )
    
    index_client.create_or_update_index(index)
    print(f"  ✅ Index '{index_name}' ready")


def chunk_text(text: str, chunk_size: int = 1000, overlap: int = 200) -> list[str]:
    """Split text into overlapping chunks for better retrieval."""
    chunks = []
    start = 0
    while start < len(text):
        end = start + chunk_size
        chunks.append(text[start:end])
        start = end - overlap
    return [c for c in chunks if c.strip()]


def index_documents(index_name: str, container_name: str = "documents") -> int:
    """Read documents from blob storage, chunk them, and index into AI Search."""
    search_endpoint = os.getenv("AZURE_SEARCH_ENDPOINT")
    storage_connection = os.getenv("AZURE_STORAGE_CONNECTION_STRING")
    credential = DefaultAzureCredential()
    
    blob_service_client = BlobServiceClient.from_connection_string(storage_connection)
    container_client = blob_service_client.get_container_client(container_name)
    
    search_client = SearchClient(
        endpoint=search_endpoint,
        index_name=index_name,
        credential=credential,
    )
    
    documents = []
    doc_counter = 0
    
    for blob in container_client.list_blobs():
        print(f"  📖 Processing: {blob.name}")
        
        blob_client = container_client.get_blob_client(blob.name)
        
        try:
            content = blob_client.download_blob().readall().decode("utf-8")
        except UnicodeDecodeError:
            print(f"    ⚠️  Skipping binary file: {blob.name}")
            continue
        
        title = Path(blob.name).stem.replace("-", " ").replace("_", " ").title()
        chunks = chunk_text(content)
        
        for i, chunk in enumerate(chunks):
            doc_counter += 1
            documents.append({
                "id": f"doc-{doc_counter:05d}",
                "content": chunk,
                "title": title,
                "source_file": blob.name,
                "chunk_id": i,
            })
    
    # Upload in batches of 100
    total_indexed = 0
    batch_size = 100
    
    for i in range(0, len(documents), batch_size):
        batch = documents[i:i + batch_size]
        result = search_client.upload_documents(documents=batch)
        succeeded = sum(1 for r in result if r.succeeded)
        total_indexed += succeeded
    
    return total_indexed


def main():
    """Main pipeline: upload → create index → index documents."""
    print("=" * 60)
    print("  📋 Document Upload & Indexing Pipeline")
    print("=" * 60)
    print()
    
    # Determine source folder
    if len(sys.argv) > 1:
        docs_folder = sys.argv[1]
    else:
        docs_folder = input("  Enter path to documents folder: ").strip()
    
    if not os.path.isdir(docs_folder):
        print(f"  ❌ Folder not found: {docs_folder}")
        sys.exit(1)
    
    index_name = os.getenv("AZURE_SEARCH_INDEX_NAME", "lab-documents-index")
    
    # Step 1: Upload
    print(f"\n📤 Step 1: Uploading documents from '{docs_folder}'...")
    uploaded = upload_to_blob(docs_folder)
    print(f"  Total uploaded: {len(uploaded)} files")
    
    # Step 2: Create/Update Index
    print(f"\n📋 Step 2: Creating/updating search index '{index_name}'...")
    create_or_update_index(index_name)
    
    # Step 3: Index Documents
    print(f"\n🔍 Step 3: Indexing documents...")
    total = index_documents(index_name)
    print(f"  Total indexed: {total} chunks")
    
    # Done
    print()
    print("=" * 60)
    print(f"  🎉 Pipeline complete!")
    print(f"     Files uploaded: {len(uploaded)}")
    print(f"     Chunks indexed: {total}")
    print(f"     Index name: {index_name}")
    print()
    print("  Your agent can now search these documents!")
    print("=" * 60)


if __name__ == "__main__":
    main()
```

---

## Step 3: Test the Complete Solution

Run the enterprise agent:

```bash
python enterprise_agent.py
```

### Test Scenarios:

Try these questions to validate all components work together:

**Knowledge Base (AI Search):**
```
🧑 You: How many days of annual leave do I get?
🧑 You: What are the pricing tiers for our cloud platform?
🧑 You: I'm a new employee. Where do I pick up my laptop?
```

**Custom Tools (Azure Functions):**
```
🧑 You: What's the weather in Seattle today?
🧑 You: How is Microsoft stock performing?
🧑 You: If I take a $400,000 mortgage at 7.25% for 30 years, what's my monthly payment?
```

**Combined (Multi-tool reasoning):**
```
🧑 You: I'm starting at Contoso next Monday. What should I expect on Day 1, and what's the weather like in Seattle?
🧑 You: Compare our Enterprise tier SLA with our Starter tier. Also what's MSFT stock at?
```

---

## Step 4: Add Your Own Documents

Use the pipeline to add custom documents:

```bash
# Create a folder with your documents
mkdir my-company-docs

# Add your files (txt, md, pdf supported)
# Then run the pipeline:
python upload_and_index.py my-company-docs
```

The agent will immediately be able to search and reference your new documents!

---

## Step 5: Production Considerations

When moving to production, consider these improvements:

### 1. Persistent Agent (Don't recreate each session)
```python
# Save agent ID after creation
agent_id = agent.id  # Store this in config/database

# Reuse in subsequent sessions
# Skip create_agent, just use the existing ID
```

### 2. Streaming Responses
```python
# Use streaming for real-time output
with project_client.agents.runs.stream(
    thread_id=thread.id,
    agent_id=agent.id,
) as stream:
    for event in stream:
        if event.type == "thread.message.delta":
            print(event.data.delta.content[0].text.value, end="", flush=True)
```

### 3. Error Handling & Retries
```python
from tenacity import retry, stop_after_attempt, wait_exponential

@retry(stop=stop_after_attempt(3), wait=wait_exponential(min=1, max=10))
def run_with_retry(project_client, thread_id, agent_id):
    return project_client.agents.runs.create_and_process(
        thread_id=thread_id, agent_id=agent_id
    )
```

### 4. Content Safety
- Enable content filters in the Foundry portal
- Add input validation for user messages
- Monitor agent responses for compliance

---

## ✅ Final Checkpoint

Verify your complete solution:

- [ ] Enterprise agent starts up with all tools configured
- [ ] Agent answers questions from knowledge base (AI Search)
- [ ] Agent calls custom tools (weather, stocks, loan calculator)
- [ ] Multi-turn conversations maintain context
- [ ] Document pipeline can ingest new files
- [ ] New documents appear in agent responses after indexing

---

## 🎓 What You've Learned

| Lab | Skill |
|-----|-------|
| Lab 0 | Azure resource provisioning, environment setup |
| Lab 1 | Foundry Agent SDK, threads, messages, runs |
| Lab 2 | Azure Blob Storage, AI Search indexing, chunking, RAG pattern |
| Lab 3 | Custom tools, function calling, Azure Functions, MCP |
| Lab 4 | End-to-end integration, production patterns |

---

## 🚀 Next Steps

1. **Explore Hosted Agents** - Package your agent as a container for managed hosting
2. **Add Evaluation** - Use Foundry's eval framework to measure agent quality
3. **Publish to Teams** - Share your agent through Microsoft Teams/M365 Copilot
4. **Add Vector Search** - Enhance AI Search with embeddings for semantic retrieval
5. **Implement Observability** - Connect Application Insights for tracing

---

## 📚 Resources

- [Microsoft Foundry Agent Service](https://learn.microsoft.com/azure/ai-services/agents/overview)
- [Azure AI Projects SDK](https://learn.microsoft.com/python/api/overview/azure/ai-projects-readme)
- [Foundry Samples (GitHub)](https://github.com/microsoft-foundry/foundry-samples)
- [Azure AI Search](https://learn.microsoft.com/azure/search/)
- [Azure Functions MCP](https://learn.microsoft.com/azure/azure-functions/functions-create-ai-enabled-apps)
- [Agent Development Lifecycle](https://learn.microsoft.com/azure/ai-services/agents/concepts/development-lifecycle)
