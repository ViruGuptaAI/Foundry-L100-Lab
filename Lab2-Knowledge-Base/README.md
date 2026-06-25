# Lab 2: Build a Knowledge Base with Azure AI Search

## Objective

Upload documents to Azure Blob Storage, index them into Azure AI Search, and connect the search index to your Foundry agent so it can answer questions grounded in your data.

---

## Architecture for This Lab

```
┌──────────────┐    Upload    ┌──────────────────┐    Indexer    ┌─────────────────┐
│  Documents   │ ──────────── │  Blob Storage    │ ────────────► │  Azure AI Search│
│  (PDF, TXT)  │              │  /documents      │               │  Vector Index   │
└──────────────┘              └──────────────────┘               └────────┬────────┘
                                                                          │
                                                                          │ AI Search Tool
                                                                          ▼
                                                                 ┌─────────────────┐
                                                                 │  Foundry Agent   │
                                                                 └─────────────────┘
```

---

## Step 1: Prepare Sample Documents

Create a `sample-docs/` folder with some sample documents your agent will use as its knowledge base.

Create `sample-docs/company-leave-policy.txt`:

```text
COMPANY LEAVE POLICY - Contoso Technologies

1. ANNUAL LEAVE
- All full-time employees are entitled to 20 days of paid annual leave per year.
- Leave accrues at 1.67 days per month of service.
- Unused leave can be carried forward up to a maximum of 5 days to the next year.
- Leave requests must be submitted at least 2 weeks in advance for periods longer than 3 days.

2. SICK LEAVE
- Employees are entitled to 12 days of paid sick leave per year.
- A medical certificate is required for absences exceeding 2 consecutive days.
- Unused sick leave does not carry forward.

3. PARENTAL LEAVE
- Primary caregivers: 16 weeks paid leave.
- Secondary caregivers: 6 weeks paid leave.
- Must be taken within the first year of the child's birth or adoption.

4. PUBLIC HOLIDAYS
- The company observes 10 public holidays per year.
- If a public holiday falls on a weekend, the following Monday is observed.

5. WORK FROM HOME
- Employees may work from home up to 3 days per week with manager approval.
- Core office days are Tuesday and Thursday.
- Remote work must be logged in the HR system by 9 AM.
```

Create `sample-docs/product-faq.txt`:

```text
PRODUCT FAQ - Contoso Cloud Platform

Q: What is Contoso Cloud Platform?
A: Contoso Cloud Platform is an enterprise-grade cloud computing solution that provides 
infrastructure as a service (IaaS), platform as a service (PaaS), and software as a 
service (SaaS) capabilities for businesses of all sizes.

Q: What are the available pricing tiers?
A: We offer three tiers:
- Starter: $99/month - Up to 10 users, 100GB storage, basic support
- Professional: $499/month - Up to 100 users, 1TB storage, priority support
- Enterprise: Custom pricing - Unlimited users, unlimited storage, dedicated support

Q: How do I migrate my existing applications?
A: We provide a Migration Toolkit that supports:
1. Lift-and-shift migrations for VMs
2. Database migration with near-zero downtime
3. Application modernization with containers
4. Hybrid cloud connectivity options

Q: What security certifications does the platform have?
A: Contoso Cloud Platform holds:
- SOC 2 Type II certification
- ISO 27001 compliance
- HIPAA compliance (Healthcare tier)
- GDPR compliance for EU data residency
- FedRAMP authorization (Government tier)

Q: What is the SLA guarantee?
A: We guarantee 99.99% uptime for production workloads on Professional and Enterprise tiers.
Starter tier SLA is 99.9%.

Q: How does auto-scaling work?
A: Auto-scaling monitors your application metrics (CPU, memory, request count) and 
automatically adjusts compute resources. You set minimum and maximum instance counts,
and scaling rules based on metric thresholds.
```

Create `sample-docs/onboarding-guide.txt`:

```text
NEW EMPLOYEE ONBOARDING GUIDE - Contoso Technologies

WEEK 1: GETTING STARTED
========================
Day 1:
- Collect laptop and badge from IT desk (Building A, Floor 2)
- Complete HR paperwork in the onboarding portal
- Set up email and Teams access
- Meet your manager and team

Day 2-3:
- Complete mandatory security training (2 hours)
- Set up development environment
- Review team wiki and documentation
- Shadow a team member

Day 4-5:
- Attend company orientation session
- Complete compliance training modules
- Get access to project repositories
- First 1:1 with your manager

WEEK 2: DEEP DIVE
==================
- Begin assigned onboarding project
- Attend architecture overview sessions
- Set up CI/CD pipeline access
- Complete remaining training modules

TOOLS AND ACCESS
================
- Email: Outlook via Microsoft 365
- Chat: Microsoft Teams
- Code: GitHub Enterprise
- CI/CD: Azure DevOps
- Documentation: Confluence
- HR Portal: Workday
- Time Tracking: Harvest

IMPORTANT CONTACTS
==================
- IT Helpdesk: it-help@contoso.com / ext. 5555
- HR Questions: hr-team@contoso.com
- Facilities: facilities@contoso.com
- Security: security@contoso.com
```

---

## Step 2: Upload Documents to Blob Storage

Create `upload_documents.py`:

```python
"""
Lab 2 - Step 2: Upload documents to Azure Blob Storage
"""
import os
from dotenv import load_dotenv
from azure.storage.blob import BlobServiceClient

load_dotenv()

connection_string = os.getenv("AZURE_STORAGE_CONNECTION_STRING")
container_name = "documents"

blob_service_client = BlobServiceClient.from_connection_string(connection_string)
container_client = blob_service_client.get_container_client(container_name)

# Upload all files from sample-docs/
docs_folder = os.path.join(os.path.dirname(__file__), "sample-docs")

print("📤 Uploading documents to Blob Storage...")
print(f"   Container: {container_name}")
print()

for filename in os.listdir(docs_folder):
    filepath = os.path.join(docs_folder, filename)
    if os.path.isfile(filepath):
        blob_client = container_client.get_blob_client(filename)
        with open(filepath, "rb") as data:
            blob_client.upload_blob(data, overwrite=True)
        print(f"  ✅ Uploaded: {filename}")

print()
print("🎉 All documents uploaded successfully!")
print(f"   Total files: {len(os.listdir(docs_folder))}")
```

Run it:
```bash
python upload_documents.py
```

---

## Step 3: Create a Search Index and Index Documents

Create `create_search_index.py`:

```python
"""
Lab 2 - Step 3: Create Azure AI Search index and index documents
"""
import os
from dotenv import load_dotenv
from azure.identity import DefaultAzureCredential
from azure.search.documents.indexes import SearchIndexClient
from azure.search.documents.indexes.models import (
    SearchIndex,
    SearchField,
    SearchFieldDataType,
    SimpleField,
    SearchableField,
    VectorSearch,
    HnswAlgorithmConfiguration,
    VectorSearchProfile,
    SemanticConfiguration,
    SemanticSearch,
    SemanticPrioritizedFields,
    SemanticField,
)
from azure.search.documents import SearchClient
from azure.storage.blob import BlobServiceClient

load_dotenv()

search_endpoint = os.getenv("AZURE_SEARCH_ENDPOINT")
index_name = os.getenv("AZURE_SEARCH_INDEX_NAME", "lab-documents-index")
credential = DefaultAzureCredential()

# ============================================================
# Part A: Create the Search Index
# ============================================================
print("📋 Creating search index...")

index_client = SearchIndexClient(endpoint=search_endpoint, credential=credential)

# Define the index schema
fields = [
    SimpleField(
        name="id",
        type=SearchFieldDataType.String,
        key=True,
        filterable=True,
    ),
    SearchableField(
        name="content",
        type=SearchFieldDataType.String,
        analyzer_name="en.microsoft",
    ),
    SearchableField(
        name="title",
        type=SearchFieldDataType.String,
        filterable=True,
        sortable=True,
    ),
    SimpleField(
        name="source_file",
        type=SearchFieldDataType.String,
        filterable=True,
    ),
    SimpleField(
        name="chunk_id",
        type=SearchFieldDataType.Int32,
        filterable=True,
    ),
]

# Configure semantic search
semantic_config = SemanticConfiguration(
    name="my-semantic-config",
    prioritized_fields=SemanticPrioritizedFields(
        content_fields=[SemanticField(field_name="content")],
        title_field=SemanticField(field_name="title"),
    ),
)

semantic_search = SemanticSearch(configurations=[semantic_config])

# Create the index
index = SearchIndex(
    name=index_name,
    fields=fields,
    semantic_search=semantic_search,
)

result = index_client.create_or_update_index(index)
print(f"  ✅ Index '{result.name}' created/updated")

# ============================================================
# Part B: Load Documents into the Index
# ============================================================
print("\n📄 Loading documents into the index...")

# Read documents from blob storage
storage_connection = os.getenv("AZURE_STORAGE_CONNECTION_STRING")
blob_service_client = BlobServiceClient.from_connection_string(storage_connection)
container_client = blob_service_client.get_container_client("documents")

search_client = SearchClient(
    endpoint=search_endpoint,
    index_name=index_name,
    credential=credential,
)


def chunk_text(text: str, chunk_size: int = 1000, overlap: int = 200) -> list[str]:
    """Split text into overlapping chunks."""
    chunks = []
    start = 0
    while start < len(text):
        end = start + chunk_size
        chunks.append(text[start:end])
        start = end - overlap
    return chunks


# Process each blob
documents_to_index = []
doc_counter = 0

blobs = container_client.list_blobs()
for blob in blobs:
    print(f"  📖 Processing: {blob.name}")
    
    # Download blob content
    blob_client = container_client.get_blob_client(blob.name)
    content = blob_client.download_blob().readall().decode("utf-8")
    
    # Chunk the content
    chunks = chunk_text(content)
    
    # Create search documents for each chunk
    title = blob.name.replace("-", " ").replace(".txt", "").replace(".pdf", "").title()
    
    for i, chunk in enumerate(chunks):
        doc_counter += 1
        documents_to_index.append({
            "id": f"doc-{doc_counter}",
            "content": chunk,
            "title": title,
            "source_file": blob.name,
            "chunk_id": i,
        })

# Upload documents to the index
print(f"\n📤 Indexing {len(documents_to_index)} document chunks...")
result = search_client.upload_documents(documents=documents_to_index)

succeeded = sum(1 for r in result if r.succeeded)
print(f"  ✅ Successfully indexed: {succeeded}/{len(documents_to_index)} chunks")

# ============================================================
# Part C: Verify with a test query
# ============================================================
print("\n🔍 Testing with a sample query...")

results = search_client.search(
    search_text="annual leave policy days",
    top=3,
    select=["title", "content", "source_file"],
)

print("\n  Top results for 'annual leave policy days':")
for i, result in enumerate(results, 1):
    print(f"  {i}. [{result['source_file']}] {result['content'][:100]}...")

print("\n🎉 Search index is ready!")
```

Run it:
```bash
python create_search_index.py
```

---

## Step 4: Connect AI Search to Your Foundry Agent

Now connect the search index to your agent using the Azure AI Search tool.

Create `agent_with_search.py`:

```python
"""
Lab 2 - Step 4: Create a Foundry agent connected to Azure AI Search
"""
import os
from dotenv import load_dotenv
from azure.ai.projects import AIProjectClient
from azure.ai.agents.models import AzureAISearchTool, ConnectionProperties
from azure.identity import DefaultAzureCredential

load_dotenv()

project_client = AIProjectClient(
    endpoint=os.getenv("PROJECT_ENDPOINT"),
    credential=DefaultAzureCredential(),
)

with project_client:
    # Configure the Azure AI Search tool
    # First, get the connection to your search service
    # You need to create a connection in the Foundry portal or via CLI first
    # (see Setup instructions in README)
    
    ai_search_tool = AzureAISearchTool(
        index_connection_id=os.getenv("AZURE_SEARCH_CONNECTION_ID"),  
        index_name=os.getenv("AZURE_SEARCH_INDEX_NAME"),
    )

    # Create agent with AI Search tool
    agent = project_client.agents.create_agent(
        model=os.getenv("MODEL_DEPLOYMENT_NAME"),
        name="knowledge-agent",
        instructions="""You are a knowledgeable company assistant for Contoso Technologies.
        
        You have access to company documents including:
        - Leave policies
        - Product FAQs  
        - Onboarding guides
        
        When answering questions:
        1. ALWAYS search your knowledge base first
        2. Cite the source document when providing information
        3. If the information isn't in your knowledge base, clearly state that
        4. Be concise and accurate""",
        tools=ai_search_tool.definitions,
        tool_resources=ai_search_tool.resources,
    )
    print(f"✅ Created knowledge agent: {agent.id}")

    # Test the agent with questions about the indexed documents
    thread = project_client.agents.threads.create()

    test_questions = [
        "How many days of annual leave do employees get?",
        "What are the pricing tiers for Contoso Cloud Platform?",
        "Where do new employees collect their laptop on Day 1?",
    ]

    for question in test_questions:
        print(f"\n🧑 Question: {question}")
        
        project_client.agents.messages.create(
            thread_id=thread.id,
            role="user",
            content=question,
        )

        run = project_client.agents.runs.create_and_process(
            thread_id=thread.id,
            agent_id=agent.id,
        )

        if run.status == "completed":
            messages = project_client.agents.messages.list(thread_id=thread.id)
            for msg in messages:
                if msg.role == "assistant":
                    for content in msg.content:
                        if hasattr(content, 'text'):
                            print(f"🤖 Answer: {content.text.value[:200]}")
                    break
        else:
            print(f"❌ Run failed: {run.last_error}")

    # Clean up
    project_client.agents.delete_agent(agent.id)
    print("\n🧹 Cleaned up.")
```

---

## Step 5: Create the Search Connection in Foundry

Before running the agent with search, you need to connect your Foundry project to the AI Search service:

### Via Foundry Portal:
1. Go to [ai.azure.com](https://ai.azure.com) → your project
2. Click **Management Center** (bottom left)
3. Select **Connected resources** → **New Connection**
4. Choose **Azure AI Search**
5. Select **Enter manually** and provide:
   - **Endpoint**: `https://foundry-lab-search.search.windows.net`
   - **Authentication**: API Key or Microsoft Entra ID
6. Click **Add connection**

### Via Azure CLI:
```bash
az ml connection create \
  --file search-connection.yml \
  --resource-group rg-foundry-lab \
  --workspace-name foundry-lab-project
```

With `search-connection.yml`:
```yaml
name: foundry-lab-search-connection
type: azure_ai_search
endpoint: https://foundry-lab-search.search.windows.net
```

After creating the connection, note the connection ID and add it to your `.env`:
```
AZURE_SEARCH_CONNECTION_ID=<connection-resource-id>
```

---

## Alternative: Agent with File Search (Simpler Approach)

If you want a simpler setup without managing a separate search service, you can use the built-in **File Search** tool which creates a managed vector store:

Create `agent_with_file_search.py`:

```python
"""
Lab 2 - Alternative: Agent with built-in File Search (managed vector store)
"""
import os
from dotenv import load_dotenv
from azure.ai.projects import AIProjectClient
from azure.ai.agents.models import FileSearchTool
from azure.identity import DefaultAzureCredential

load_dotenv()

project_client = AIProjectClient(
    endpoint=os.getenv("PROJECT_ENDPOINT"),
    credential=DefaultAzureCredential(),
)

with project_client:
    # Upload files to the agent's file storage
    print("📤 Uploading files...")
    
    docs_folder = os.path.join(os.path.dirname(__file__), "sample-docs")
    file_ids = []
    
    for filename in os.listdir(docs_folder):
        filepath = os.path.join(docs_folder, filename)
        if os.path.isfile(filepath):
            uploaded = project_client.agents.files.upload(
                file_path=filepath,
                purpose="assistants",
            )
            file_ids.append(uploaded.id)
            print(f"  ✅ Uploaded: {filename} → {uploaded.id}")

    # Create a vector store from the uploaded files
    print("\n📊 Creating vector store...")
    vector_store = project_client.agents.vector_stores.create_and_poll(
        file_ids=file_ids,
        name="lab-knowledge-base",
    )
    print(f"  ✅ Vector store: {vector_store.id} ({vector_store.file_counts})")

    # Create File Search tool
    file_search_tool = FileSearchTool(vector_store_ids=[vector_store.id])

    # Create agent with File Search
    agent = project_client.agents.create_agent(
        model=os.getenv("MODEL_DEPLOYMENT_NAME"),
        name="file-search-agent",
        instructions="""You are a helpful company assistant. 
        Search your knowledge base to answer questions about company policies,
        products, and procedures. Always cite your sources.""",
        tools=file_search_tool.definitions,
        tool_resources=file_search_tool.resources,
    )
    print(f"\n✅ Agent with File Search: {agent.id}")

    # Test it
    thread = project_client.agents.threads.create()
    
    project_client.agents.messages.create(
        thread_id=thread.id,
        role="user",
        content="What is the work from home policy? How many days can I work remotely?",
    )

    run = project_client.agents.runs.create_and_process(
        thread_id=thread.id,
        agent_id=agent.id,
    )

    if run.status == "completed":
        messages = project_client.agents.messages.list(thread_id=thread.id)
        for msg in messages:
            if msg.role == "assistant":
                for content in msg.content:
                    if hasattr(content, 'text'):
                        print(f"\n🤖 Answer:\n{content.text.value}")
                break

    # Clean up
    project_client.agents.delete_agent(agent.id)
    print("\n🧹 Cleaned up.")
```

---

## ✅ Checkpoint

Before proceeding to Lab 3, ensure:

- [ ] Documents uploaded to Blob Storage
- [ ] Azure AI Search index created with document chunks
- [ ] Search queries return relevant results
- [ ] Agent with AI Search tool answers questions from your documents
- [ ] You understand the document → chunk → index → search → agent flow

---

## Key Takeaways

1. **Blob Storage** is your document store - upload PDFs, docs, text files
2. **Azure AI Search** provides full-text + semantic search over your content
3. **Chunking** is essential - large documents must be split for effective retrieval
4. **The AI Search Tool** connects your agent to the search index automatically
5. **File Search** is an easier alternative for simple use cases (managed vector store)
6. **Grounding** = agent answers are based on YOUR data, not just general knowledge

---

## Next: [Lab 3 - Add Custom Tools via Azure Functions →](../Lab3-Custom-Tools/README.md)
