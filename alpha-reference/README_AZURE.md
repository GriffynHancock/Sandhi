# Azure Deployment Guide (Sandhi)

This guide contains scripts and instructions to deploy the Sandhi backend to Azure App Service.

Important: Run these scripts locally. They require the Azure CLI and your interactive login.

Prerequisites
- Azure CLI installed: https://aka.ms/InstallAzureCli
- Logged in with `az login` (the scripts will prompt if not logged in)
- You have an Azure subscription (student credits are fine)
- From the repo root

Files added
- `azure_setup_and_deploy.sh` — setup, create resource group/plan, create webapp, zip-deploy
- `azure_start_stop.sh` — start/stop the deployed App Service

Quick usage
1. Make scripts executable (if not already):

```bash
chmod +x azure_setup_and_deploy.sh azure_start_stop.sh
```

2. Run the setup & deploy script:

```bash
./azure_setup_and_deploy.sh
```

The script will:
- Prompt to authenticate (runs `az login` if needed)
- Show current subscription
- Create the resource group and App Service plan
- Create the web app (you must provide a globally unique app name)
- Configure the startup command to run Uvicorn
- Zip and deploy the repo to App Service

3. Start/stop the app from your machine:

```bash
# Stop the app
./azure_start_stop.sh stop <appname> <resource-group>

# Start the app
./azure_start_stop.sh start <appname> <resource-group>
```

Notes & Caveats
- App Service will run your Python app via the startup command set in the script. Startup command uses `uvicorn sandhi_cli.api_v2:app --host 0.0.0.0 --port 8001`.
- Ensure you added any required production dependencies to a `requirements.txt` in the repo root. The App Service will use your deployed files; if you rely on a virtualenv or OS packages, consider containerizing instead.
- For a tiny demo (3–4 users), an App Service on a small plan (B1) should be sufficient. Monitor usage and scale down/up as needed.
- To host the frontend, GitHub Pages is recommended and cheaper; the frontend should be built with a base path if hosted under a repo path.

Security
- Do NOT share your Azure credentials. `az login` opens your browser and performs OAuth.
- The scripts run locally and perform actions in your subscription, so review them before running.

If you want, I can:
- Add a GitHub Actions workflow to build and deploy the frontend to GitHub Pages
- Add an alternative script to deploy a Docker container to Azure Container Instances or Azure Web App for Containers
- Help you run the CLI commands and interpret the `az account show` / `az webapp list` outputs you get after login
