# Saris Agent

Saris Agent for real estate knowledge base management and general usage.

## Prerequisites

- Python 3.12 or higher
- Google Cloud CLI
- Google ADK (Agent Development Kit)

## Installation

### 1. Install Google Cloud CLI and ADK

First, install the required tools:

```bash
# Install Google Cloud CLI if not already installed
# https://cloud.google.com/sdk/docs/install

# Install Google ADK
pip install google-adk

# Install project dependencies
pip install -r requirements.txt

# Fix ADK Web if broken
pip install --upgrade --force-reinstall --no-cache-dir google-adk
```

### 2. Set up Google Cloud Authentication

Authenticate with Google Cloud:

```bash
# Update Google Cloud components
gcloud components update

# Authenticate with Google Cloud
gcloud auth login

# Set your project ID
gcloud config set project YOUR_PROJECT_ID

# Create application default credentials
gcloud auth application-default login
```

### 3. Configure Environment Variables

Create a `.env` file in the project using the `.env_template` file:

```env
# Google Cloud Project ID
GOOGLE_CLOUD_PROJECT=your-project-id

# Vertex AI Region
VERTEX_AI_REGION=us-central1

# Egnyte Configuration (if using Egnyte integration)
EGNYTE_DOMAIN=your-domain.egnyte.com
EGNYTE_CLIENT_ID=your-client-id
EGNYTE_CLIENT_SECRET=your-client-secret

# Agent Configuration
AGENT_NAME=saris-agent
```

## Development

### Running ADK Application Locally

To run the Saris ADK application locally:

#### 1. Start the ADK Application

Run the ADK application in a web interface:

```bash
adk web
```

Once running, the ADK application will typically be available at:
- **Local URL**: `http://localhost:8080`
- **Agent UI**: `http://localhost:8080/agent`

#### 2. Debugging

To run with debugging enabled:

```bash
# Run with debug logging
adk run agent.py --log-level=DEBUG
```

### Running Tests

```bash
python -m pytest
```

## Egnyte API Setup

The agent supports two authentication methods:

### Option 1: Client Credentials Flow (Recommended for Server Applications)

1. Create an Internal App in Egnyte:
   - Go to: https://developers.egnyte.com
   - Click "My Apps" and then "Create New App"
   - Choose "Internal Application"
   - Set required permissions (Egnyte API, Files, etc.)
   - Save the generated CLIENT ID and CLIENT SECRET

2. Configure environment variables:
   - Set `EGNYTE_AUTH_FLOW=client_credentials`
   - Set `EGNYTE_DOMAIN` to your Egnyte domain (e.g., saristest)
   - Set `EGNYTE_CLIENT_ID` to your app's client ID
   - Set `EGNYTE_CLIENT_SECRET` to your app's client secret

### Option 2: Implicit Grant Flow (Requires User Interaction)

1. Create an Internal App in Egnyte:
   - Go to: https://developers.egnyte.com
   - Click "My Apps" and then "Create New App"
   - Choose "Internal Application"
   - Set required permissions (Egnyte API, Files, etc.)
   - Save the generated CLIENT ID

2. Configure environment variables:
   - Set `EGNYTE_AUTH_FLOW=implicit`
   - Set `EGNYTE_DOMAIN` to your Egnyte domain (e.g., saristest)
   - Set `EGNYTE_CLIENT_ID` to your app's client ID
   - Optionally set `EGNYTE_REDIRECT_URI` and `EGNYTE_SCOPE`

3. Test the integration:
   - Run `python test_egnyte.py` to verify connectivity

## Areas to Improve

1. All agents can read documents. Abstract is not needed in this case. Maybe the 3 agents will have to be built separately
   - Sub agents can be used instead for reading Egnyte files for example
2. Need more research on how root_agent works. Orchestration is not efficient.
3. Next possible steps:
   - Training on SRS data
   - Connecting to Egnyte (the method will depend on the team's answer regarding the first point)
   - Make Compose generate PDF files


##### Cloud Run Deployment
To deploy the agent to Google Cloud Run, use the following command:

```bash
gcloud run deploy saris-agent-service-dev --source . --region $env:GOOGLE_CLOUD_LOCATION --project $env:GOOGLE_CLOUD_PROJECT --env-vars-file env.json --add-cloudsql-instances srs-ai-enablement:us-central1:dev-saris-db
```
Note that depending of the OS you need to reference the environment variables in a different way