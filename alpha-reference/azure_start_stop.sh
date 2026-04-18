#!/usr/bin/env bash

# Simple start/stop script for App Service webapp
# Usage: ./azure_start_stop.sh start <appname> <resource-group>
#        ./azure_start_stop.sh stop  <appname> <resource-group>

set -euo pipefail

if [ "$#" -lt 3 ]; then
  echo "Usage: $0 start|stop <appname> <resource-group>"
  exit 2
fi

ACTION="$1"
APPNAME="$2"
RG="$3"

command -v az >/dev/null 2>&1 || { echo "Please install the Azure CLI: https://aka.ms/InstallAzureCli"; exit 1; }

if [ "$ACTION" = "start" ]; then
  echo "Starting webapp $APPNAME in resource group $RG..."
  az webapp start --name "$APPNAME" --resource-group "$RG"
  echo "Started. URL: https://$APPNAME.azurewebsites.net"
elif [ "$ACTION" = "stop" ]; then
  echo "Stopping webapp $APPNAME in resource group $RG..."
  az webapp stop --name "$APPNAME" --resource-group "$RG"
  echo "Stopped."
else
  echo "Unknown action: $ACTION"
  exit 2
fi
