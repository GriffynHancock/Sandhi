#!/usr/bin/env bash

# Azure Setup & Deploy Script for Sandhi (App Service)
# Run this locally. It will guide you to authenticate and deploy the Python backend.

set -euo pipefail

PROJECT_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$PROJECT_ROOT"

echo "=== Sandhi Azure Setup & Deploy ==="

# Check prerequisites
command -v az >/dev/null 2>&1 || { echo "Please install the Azure CLI: https://aka.ms/InstallAzureCli"; exit 1; }
command -v zip >/dev/null 2>&1 || { echo "Please install zip utility (apt / brew)."; exit 1; }

# Prompt for login
echo "1) Authenticate with Azure (opens browser)..."
az account show >/dev/null 2>&1 || az login

# Show current subscription
echo ""
echo "Current Azure account & subscription:"
az account show --output table

# Ask for resource group and app name
read -p "Enter a resource group name to create/use (default: sandhi-rg): " RG
RG=${RG:-sandhi-rg}
read -p "Enter an App Service name (must be globally unique, e.g. sandhi-demo-<yourname>): " APPNAME
if [ -z "$APPNAME" ]; then
  echo "App name is required. Exiting."; exit 1
fi

LOCATION="australiaeast"
SKU="B1"
PLAN_NAME="sandhi-plan"

echo ""
read -p "Create resource group '$RG' in $LOCATION? [Y/n] " yn
yn=${yn:-Y}
if [[ "$yn" =~ ^[Yy] ]]; then
  az group create -n "$RG" -l $LOCATION --output none
  echo "Created/ensured resource group: $RG"
fi

# Create App Service plan
echo "Creating App Service plan ($PLAN_NAME) with SKU $SKU..."
az appservice plan create --name "$PLAN_NAME" --resource-group "$RG" --sku $SKU --is-linux --output none

# Create web app with Python runtime
PY_RUNTIME="PYTHON|3.11"

echo "Creating Web App $APPNAME (runtime: $PY_RUNTIME)..."
az webapp create --resource-group "$RG" --plan "$PLAN_NAME" --name "$APPNAME" --runtime "$PY_RUNTIME" --output none

echo "Setting startup command to run uvicorn on port 8001..."
# Set startup command for Uvicorn
az webapp config set --resource-group "$RG" --name "$APPNAME" --startup-file "uvicorn sandhi_cli.api_v2:app --host 0.0.0.0 --port 8001" --output none

# Verify requirements.txt exists
if [ ! -f "requirements.txt" ]; then
  echo "ERROR: requirements.txt not found. Create it with: source .venv/bin/activate && pip freeze > requirements.txt"
  exit 1
fi
echo "✓ requirements.txt found"

# Zip and deploy
echo "Preparing app archive (app.zip). This excludes node_modules and .venv..."
zip -r app.zip . -x "*.venv*" "venv/*" "node_modules/*" "Sandhi UI/node_modules/*" ".logs/*" ".git/*" "app.zip" 2>/dev/null || true

echo "Deploying app.zip to $APPNAME..."
az webapp deployment source config-zip --resource-group "$RG" --name "$APPNAME" --src app.zip --output table

echo ""
echo "Deployment complete. App URL: https://$APPNAME.azurewebsites.net"

echo "Note: If your backend binds to port 8001, App Service will forward incoming HTTP traffic to the app (startup command used)."

echo "To stop/start the app, use: ./azure_start_stop.sh start|stop <appname> <resource-group>"

exit 0
