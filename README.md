# Microsoft Foundry L100 - Hands-on Lab

## Build Intelligent Agents with Microsoft Foundry

Welcome to the Microsoft Foundry Level 100 hands-on lab! In this workshop, you'll build an end-to-end AI agent solution using Microsoft Foundry's Agent Service, Azure AI Search, and custom tools.

---

## 🎯 What You'll Build

By the end of this lab, you'll have:

1. **A Foundry Agent** - An AI agent created using the Azure AI Agents SDK (Python)
2. **A Knowledge Base** - Documents stored in Azure Blob Storage, indexed into Azure AI Search
3. **Custom Tools** - An Azure Function App exposing API endpoints as MCP tools for your agent
4. **An End-to-End Solution** - Your agent can chat with your indexed data using AI Search + custom tools

---

## 🏗️ Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                        End User                                  │
└──────────────────────────────┬──────────────────────────────────┘
                               │
                               ▼
┌─────────────────────────────────────────────────────────────────┐
│                   Microsoft Foundry Agent                         │
│  ┌─────────────┐  ┌──────────────┐  ┌───────────────────────┐  │
│  │  GPT-4o     │  │ Instructions │  │       Tools           │  │
│  │  Model      │  │  & Prompts   │  │                       │  │
│  └─────────────┘  └──────────────┘  │  • Azure AI Search    │  │
│                                      │  • Custom MCP Tools   │  │
│                                      │  • Code Interpreter   │  │
│                                      └───────────────────────┘  │
└───────────────────┬────────────────────────┬────────────────────┘
                    │                        │
                    ▼                        ▼
┌──────────────────────────┐  ┌────────────────────────────────┐
│   Azure AI Search        │  │   Azure Function App (MCP)     │
│                          │  │                                │
│  • Vector Index          │  │  • /api/get-weather            │
│  • Full-text Search      │  │  • /api/get-stock-price        │
│  • Hybrid Search         │  │  • /api/calculate-loan         │
│                          │  │                                │
└────────────┬─────────────┘  └────────────────────────────────┘
             │
             ▼
┌──────────────────────────┐
│   Azure Blob Storage     │
│                          │
│  • PDF documents         │
│  • Company policies      │
│  • Product manuals       │
│                          │
└──────────────────────────┘
```

---

## 📚 Lab Modules

| Module | Title | Duration | Description |
|--------|-------|----------|-------------|
| [Lab 0](./Lab0-Setup/README.md) | Prerequisites & Environment Setup | 20 min | Set up Azure resources and development environment |
| [Lab 1](./Lab1-Create-Agent/README.md) | Create Your First Foundry Agent | 30 min | Build a basic agent using the Azure AI Agents SDK |
| [Lab 2](./Lab2-Knowledge-Base/README.md) | Build a Knowledge Base with AI Search | 40 min | Index documents from Blob Storage into Azure AI Search |
| [Lab 3](./Lab3-Custom-Tools/README.md) | Add Custom Tools via Azure Functions | 40 min | Deploy an Azure Function App as MCP tools |
| [Lab 4](./Lab4-End-to-End/README.md) | End-to-End Intelligent Agent | 30 min | Wire everything together into a production-ready agent |

---

## 🛠️ Technology Stack

| Component | Technology | Purpose |
|-----------|-----------|---------|
| Agent Platform | Microsoft Foundry Agent Service | Managed agent runtime, scaling, identity |
| Agent SDK | `azure-ai-projects` (Python) | Create, configure, and invoke agents |
| Knowledge Store | Azure AI Search | Vector + full-text search over documents |
| Document Storage | Azure Blob Storage | Store source documents (PDFs, docs) |
| Custom Tools | Azure Functions (Python) | Expose custom APIs as MCP tools |
| Model | GPT-4o | Reasoning and language capabilities |
| Authentication | Microsoft Entra ID / DefaultAzureCredential | Secure, keyless access |

---

## 📋 Prerequisites

- Azure Subscription with **Contributor** or **Owner** access
- Python 3.10+
- Azure CLI (`az`) installed and logged in
- VS Code with Python extension
- Basic familiarity with Python and REST APIs

---

## 🚀 Getting Started

Start with [Lab 0 - Prerequisites & Setup](./Lab0-Setup/README.md) to prepare your environment.

---

## 📖 Additional Resources

- [Microsoft Foundry Agent Service Overview](https://learn.microsoft.com/azure/ai-services/agents/overview)
- [Azure AI Projects SDK (Python)](https://learn.microsoft.com/python/api/overview/azure/ai-projects-readme)
- [Azure AI Search Documentation](https://learn.microsoft.com/azure/search/search-what-is-azure-search)
- [Foundry Samples on GitHub](https://github.com/microsoft-foundry/foundry-samples)
- [Azure Functions MCP Integration](https://learn.microsoft.com/azure/azure-functions/functions-create-ai-enabled-apps)
