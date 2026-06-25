# Lab 0: Prerequisites & Environment Setup

## Objective

Set up all Azure resources and local development tools needed for this workshop.

---

## Step 1: Verify Prerequisites

Ensure you have the following installed:

```powershell
# Check Python version (3.10+ required)
python --version

# Check Azure CLI
az --version

# Check if logged into Azure
az account show
```

If not logged in:
```bash
az login
```

---

## Step 2: Set Environment Variables

Create a `.env` file in the root of this lab folder. You'll populate values as you create resources.

```bash
# .env file - DO NOT COMMIT TO SOURCE CONTROL
AZURE_SUBSCRIPTION_ID=<your-subscription-id>
AZURE_RESOURCE_GROUP=rg-foundry-lab
AZURE_LOCATION=eastus2

# Foundry Project (populated in Lab 1)
PROJECT_ENDPOINT=
MODEL_DEPLOYMENT_NAME=gpt-4o

# Azure AI Search (populated in Lab 2)
AZURE_SEARCH_ENDPOINT=
AZURE_SEARCH_INDEX_NAME=lab-documents-index

# Azure Storage (populated in Lab 2)
AZURE_STORAGE_ACCOUNT_NAME=
AZURE_STORAGE_CONNECTION_STRING=

# Azure Function App (populated in Lab 3)
FUNCTION_APP_URL=
```

---

## Step 3: Create Azure Resource Group

```bash
az group create \
  --name rg-foundry-lab \
  --location eastus2
```

---

## Step 4: Create a Microsoft Foundry Project

### Option A: Using the Foundry Portal (Recommended for first-time users)

1. Navigate to [https://ai.azure.com](https://ai.azure.com)
2. Click **"Create an agent"** on the home page
3. Enter project name: `foundry-lab-project`
4. Select your subscription and region (`East US 2`)
5. Click **Create** and wait for provisioning

### Option B: Using Azure CLI

```bash
# Create an AI Services account (Foundry resource)
az cognitiveservices account create \
  --name foundry-lab-account \
  --resource-group rg-foundry-lab \
  --kind AIServices \
  --sku S0 \
  --location eastus2

# Create the Foundry project
az ai project create \
  --name foundry-lab-project \
  --resource-group rg-foundry-lab \
  --account-name foundry-lab-account
```

### Get Your Project Endpoint

Your project endpoint will be in the format:
```
https://<AIFoundryResourceName>.services.ai.azure.com/api/projects/<ProjectName>
```

Find this in the Foundry portal under your project **Overview** > **Libraries** > **Foundry**.

Update your `.env` file:
```
PROJECT_ENDPOINT=https://foundry-lab-account.services.ai.azure.com/api/projects/foundry-lab-project
```

---

## Step 5: Deploy a Model

If a model wasn't automatically deployed:

1. In the Foundry portal, go to **Models + Endpoints**
2. Click **Deploy model** > **Deploy base model**
3. Select **gpt-4o**
4. Name the deployment: `gpt-4o`
5. Click **Deploy**

---

## Step 6: Assign RBAC Roles

Ensure your user has the **Foundry User** role on the project:

```bash
# Get your user object ID
USER_OBJECT_ID=$(az ad signed-in-user show --query id -o tsv)

# Assign Foundry User role at the project scope
az role assignment create \
  --assignee $USER_OBJECT_ID \
  --role "Azure AI Developer" \
  --scope /subscriptions/<sub-id>/resourceGroups/rg-foundry-lab/providers/Microsoft.CognitiveServices/accounts/foundry-lab-account/projects/foundry-lab-project
```

---

## Step 7: Set Up Python Environment

```bash
# Create virtual environment
python -m venv .venv

# Activate (Windows)
.venv\Scripts\activate

# Activate (macOS/Linux)
# source .venv/bin/activate

# Install required packages
pip install azure-ai-projects azure-identity azure-search-documents azure-storage-blob python-dotenv
```

---

## Step 8: Create Azure AI Search Service

```bash
az search service create \
  --name foundry-lab-search \
  --resource-group rg-foundry-lab \
  --sku basic \
  --location eastus2

# Get the search endpoint
az search service show \
  --name foundry-lab-search \
  --resource-group rg-foundry-lab \
  --query "hostName" -o tsv
```

Update your `.env`:
```
AZURE_SEARCH_ENDPOINT=https://foundry-lab-search.search.windows.net
```

---

## Step 9: Create Azure Storage Account

```bash
az storage account create \
  --name foundrylabstorage \
  --resource-group rg-foundry-lab \
  --location eastus2 \
  --sku Standard_LRS

# Create a blob container for documents
az storage container create \
  --name documents \
  --account-name foundrylabstorage

# Get connection string
az storage account show-connection-string \
  --name foundrylabstorage \
  --resource-group rg-foundry-lab \
  --query connectionString -o tsv
```

Update your `.env`:
```
AZURE_STORAGE_ACCOUNT_NAME=foundrylabstorage
AZURE_STORAGE_CONNECTION_STRING=<connection-string-from-above>
```

---

## Step 10: Verify Setup

Run the verification script:

```bash
python verify_setup.py
```

---

## ✅ Checkpoint

Before proceeding to Lab 1, ensure:

- [ ] Python 3.10+ installed
- [ ] Azure CLI logged in
- [ ] Resource group `rg-foundry-lab` created
- [ ] Microsoft Foundry project created with endpoint
- [ ] GPT-4o model deployed
- [ ] Azure AI Search service created
- [ ] Azure Storage account + `documents` container created
- [ ] `.env` file populated with all values
- [ ] Python virtual environment with packages installed

---

## Next: [Lab 1 - Create Your First Foundry Agent →](../Lab1-Create-Agent/README.md)
