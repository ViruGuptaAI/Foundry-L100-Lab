# Lab 1: Create Your First Foundry Agent

## Objective

Build a basic AI agent using the Microsoft Foundry Agent Service and the `azure-ai-projects` Python SDK. You'll learn the core concepts: creating agents, threads, messages, and runs.

---

## Key Concepts

| Concept | Description |
|---------|-------------|
| **Agent** | An AI entity with a model, instructions, and tools that can reason and act |
| **Thread** | A conversation session between a user and an agent |
| **Message** | A single message (user or assistant) within a thread |
| **Run** | An execution of the agent on a thread to generate a response |
| **Tools** | Capabilities the agent can use (Code Interpreter, AI Search, Functions, etc.) |

---

## Step 1: Create a Basic Agent

Create a file called `create_agent.py`:

```python
"""
Lab 1 - Step 1: Create a basic Foundry agent
"""
import os
from dotenv import load_dotenv
from azure.ai.projects import AIProjectClient
from azure.identity import DefaultAzureCredential

load_dotenv()

# Initialize the client
project_client = AIProjectClient(
    endpoint=os.getenv("PROJECT_ENDPOINT"),
    credential=DefaultAzureCredential(),
)

with project_client:
    # Create an agent
    agent = project_client.agents.create_agent(
        model=os.getenv("MODEL_DEPLOYMENT_NAME"),
        name="lab-assistant",
        instructions="""You are a helpful lab assistant for a technology company. 
        You help employees find information about company policies, products, and procedures.
        Be concise, professional, and accurate in your responses.
        If you don't know something, say so clearly.""",
    )
    print(f"✅ Created agent: {agent.id}")
    print(f"   Name: {agent.name}")
    print(f"   Model: {agent.model}")
```

Run it:
```bash
python create_agent.py
```

**Expected output:**
```
✅ Created agent: asst_abc123xyz
   Name: lab-assistant
   Model: gpt-4o
```

---

## Step 2: Have a Conversation with Your Agent

Create `chat_with_agent.py`:

```python
"""
Lab 1 - Step 2: Chat with your Foundry agent
"""
import os
from dotenv import load_dotenv
from azure.ai.projects import AIProjectClient
from azure.identity import DefaultAzureCredential

load_dotenv()

project_client = AIProjectClient(
    endpoint=os.getenv("PROJECT_ENDPOINT"),
    credential=DefaultAzureCredential(),
)

with project_client:
    # Create the agent
    agent = project_client.agents.create_agent(
        model=os.getenv("MODEL_DEPLOYMENT_NAME"),
        name="lab-assistant",
        instructions="""You are a helpful lab assistant for a technology company.
        You help employees with questions about technology, coding, and best practices.
        Be concise and professional.""",
    )
    print(f"✅ Agent created: {agent.id}")

    # Create a thread (conversation session)
    thread = project_client.agents.threads.create()
    print(f"✅ Thread created: {thread.id}")

    # Send a message
    message = project_client.agents.messages.create(
        thread_id=thread.id,
        role="user",
        content="What are the key benefits of using AI agents in enterprise applications?",
    )
    print(f"📤 Message sent: {message['id']}")

    # Run the agent to get a response
    run = project_client.agents.runs.create_and_process(
        thread_id=thread.id,
        agent_id=agent.id,
    )
    print(f"🏃 Run completed with status: {run.status}")

    # Retrieve and display messages
    if run.status == "completed":
        messages = project_client.agents.messages.list(thread_id=thread.id)
        
        print("\n" + "=" * 60)
        print("💬 CONVERSATION")
        print("=" * 60)
        
        for msg in reversed(list(messages)):
            role = "🧑 User" if msg.role == "user" else "🤖 Agent"
            for content in msg.content:
                if hasattr(content, 'text'):
                    print(f"\n{role}:")
                    print(f"  {content.text.value}")
        print("=" * 60)
    else:
        print(f"❌ Run failed: {run.last_error}")

    # Clean up
    project_client.agents.delete_agent(agent.id)
    print("\n🧹 Agent deleted.")
```

Run it:
```bash
python chat_with_agent.py
```

---

## Step 3: Multi-turn Conversation

Create `multi_turn_chat.py`:

```python
"""
Lab 1 - Step 3: Multi-turn conversation with your agent
"""
import os
from dotenv import load_dotenv
from azure.ai.projects import AIProjectClient
from azure.identity import DefaultAzureCredential

load_dotenv()

project_client = AIProjectClient(
    endpoint=os.getenv("PROJECT_ENDPOINT"),
    credential=DefaultAzureCredential(),
)

with project_client:
    # Create agent
    agent = project_client.agents.create_agent(
        model=os.getenv("MODEL_DEPLOYMENT_NAME"),
        name="tech-advisor",
        instructions="""You are a senior technology advisor. You help with:
        - Architecture decisions
        - Technology stack recommendations  
        - Best practices for cloud-native applications
        Remember context from earlier in the conversation.""",
    )

    # Create thread
    thread = project_client.agents.threads.create()
    print("💬 Starting multi-turn conversation...\n")

    # Define conversation turns
    questions = [
        "I'm building a customer support chatbot. What Azure services should I consider?",
        "How would AI Search fit into that architecture?",
        "What about adding custom tools for the agent to call our internal APIs?",
    ]

    for i, question in enumerate(questions, 1):
        print(f"🧑 Turn {i}: {question}")
        
        # Send message
        project_client.agents.messages.create(
            thread_id=thread.id,
            role="user",
            content=question,
        )

        # Run agent
        run = project_client.agents.runs.create_and_process(
            thread_id=thread.id,
            agent_id=agent.id,
        )

        if run.status == "completed":
            # Get the latest assistant message
            messages = project_client.agents.messages.list(thread_id=thread.id)
            for msg in messages:
                if msg.role == "assistant":
                    for content in msg.content:
                        if hasattr(content, 'text'):
                            print(f"🤖 Agent: {content.text.value[:300]}...")
                    break
        print()

    # Clean up
    project_client.agents.delete_agent(agent.id)
    print("✅ Done! Agent cleaned up.")
```

Run it:
```bash
python multi_turn_chat.py
```

---

## Step 4: Agent with Code Interpreter

Create `agent_with_code_interpreter.py`:

```python
"""
Lab 1 - Step 4: Agent with Code Interpreter tool
"""
import os
from dotenv import load_dotenv
from azure.ai.projects import AIProjectClient
from azure.ai.agents.models import CodeInterpreterTool
from azure.identity import DefaultAzureCredential

load_dotenv()

project_client = AIProjectClient(
    endpoint=os.getenv("PROJECT_ENDPOINT"),
    credential=DefaultAzureCredential(),
)

with project_client:
    # Create Code Interpreter tool
    code_interpreter = CodeInterpreterTool()

    # Create agent with the tool
    agent = project_client.agents.create_agent(
        model=os.getenv("MODEL_DEPLOYMENT_NAME"),
        name="data-analyst",
        instructions="""You are a data analyst assistant. 
        Use the Code Interpreter to perform calculations, create visualizations,
        and analyze data. Show your work step by step.""",
        tools=code_interpreter.definitions,
        tool_resources=code_interpreter.resources,
    )
    print(f"✅ Agent with Code Interpreter: {agent.id}")

    # Create thread and send a data analysis question
    thread = project_client.agents.threads.create()

    project_client.agents.messages.create(
        thread_id=thread.id,
        role="user",
        content="""Calculate the compound interest on a $10,000 investment 
        at 7% annual rate over 10 years, compounded monthly. 
        Show the year-by-year growth.""",
    )

    # Run the agent
    run = project_client.agents.runs.create_and_process(
        thread_id=thread.id,
        agent_id=agent.id,
    )

    print(f"🏃 Run status: {run.status}")

    if run.status == "completed":
        messages = project_client.agents.messages.list(thread_id=thread.id)
        for msg in messages:
            if msg.role == "assistant":
                for content in msg.content:
                    if hasattr(content, 'text'):
                        print(f"\n🤖 Agent:\n{content.text.value}")
                break

    # Clean up
    project_client.agents.delete_agent(agent.id)
    print("\n🧹 Cleaned up.")
```

---

## 🧪 Challenge Exercise

Modify the agent to:
1. Accept user input from the terminal (use `input()`)
2. Support an interactive loop where you can keep chatting
3. Add a "quit" command to exit and clean up

<details>
<summary>💡 Hint</summary>

```python
while True:
    user_input = input("\n🧑 You: ")
    if user_input.lower() in ["quit", "exit", "q"]:
        break
    # Send message, run agent, print response...
```
</details>

---

## ✅ Checkpoint

Before proceeding to Lab 2, ensure:

- [ ] You can create an agent using the SDK
- [ ] You can send messages and get responses
- [ ] Multi-turn conversations work (agent remembers context)
- [ ] Code Interpreter tool works
- [ ] You understand: Agent → Thread → Message → Run flow

---

## Key Takeaways

1. **Agents are stateless** - instructions + model + tools define behavior
2. **Threads maintain state** - conversation history is stored per thread
3. **Runs execute the agent** - each run processes pending messages
4. **Tools extend capabilities** - Code Interpreter, AI Search, custom functions
5. **Authentication is keyless** - `DefaultAzureCredential` + RBAC roles

---

## Next: [Lab 2 - Build a Knowledge Base with AI Search →](../Lab2-Knowledge-Base/README.md)
