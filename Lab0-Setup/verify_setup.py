"""
Verify that all prerequisites are correctly set up for the Foundry L100 Lab.
"""

import os
import sys
from dotenv import load_dotenv

load_dotenv()

def check_env_var(name: str, required: bool = True) -> bool:
    value = os.getenv(name)
    if value:
        # Mask sensitive values
        display = value[:20] + "..." if len(value) > 20 else value
        print(f"  ✅ {name} = {display}")
        return True
    else:
        symbol = "❌" if required else "⚠️"
        print(f"  {symbol} {name} is not set")
        return not required


def main():
    print("=" * 60)
    print("  Microsoft Foundry L100 Lab - Setup Verification")
    print("=" * 60)
    print()

    all_good = True

    # Check Python version
    print("🐍 Python Version:")
    v = sys.version_info
    if v.major >= 3 and v.minor >= 10:
        print(f"  ✅ Python {v.major}.{v.minor}.{v.micro}")
    else:
        print(f"  ❌ Python {v.major}.{v.minor}.{v.micro} (need 3.10+)")
        all_good = False
    print()

    # Check required packages
    print("📦 Required Packages:")
    packages = [
        "azure.ai.projects",
        "azure.identity",
        "azure.search.documents",
        "azure.storage.blob",
    ]
    for pkg in packages:
        try:
            __import__(pkg)
            print(f"  ✅ {pkg}")
        except ImportError:
            print(f"  ❌ {pkg} - run: pip install {pkg.replace('.', '-')}")
            all_good = False
    print()

    # Check environment variables
    print("🔑 Environment Variables:")
    required_vars = [
        "AZURE_SUBSCRIPTION_ID",
        "AZURE_RESOURCE_GROUP",
        "PROJECT_ENDPOINT",
        "MODEL_DEPLOYMENT_NAME",
        "AZURE_SEARCH_ENDPOINT",
        "AZURE_SEARCH_INDEX_NAME",
        "AZURE_STORAGE_ACCOUNT_NAME",
    ]
    for var in required_vars:
        if not check_env_var(var):
            all_good = False
    print()

    # Check Azure CLI login
    print("☁️  Azure CLI:")
    try:
        import subprocess
        result = subprocess.run(
            ["az", "account", "show", "--query", "name", "-o", "tsv"],
            capture_output=True, text=True, timeout=10
        )
        if result.returncode == 0:
            print(f"  ✅ Logged in as: {result.stdout.strip()}")
        else:
            print("  ❌ Not logged in. Run: az login")
            all_good = False
    except Exception as e:
        print(f"  ❌ Azure CLI not found or error: {e}")
        all_good = False
    print()

    # Summary
    print("=" * 60)
    if all_good:
        print("  🎉 All checks passed! You're ready for Lab 1.")
    else:
        print("  ⚠️  Some checks failed. Please fix the issues above.")
    print("=" * 60)


if __name__ == "__main__":
    main()
