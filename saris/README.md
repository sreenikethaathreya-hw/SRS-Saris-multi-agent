# Saris Agent

Saris Agent for real estate knowledge base management and general usage.

## Prerequisites

- Python 3.12 or higher
- uv (Python package manager)

## Installation

### 1. Install uv

First, install uv using one of the following methods:

**Using pip:**
```bash
pip install uv
```

### 2. Initialize Project Dependencies

Navigate to the project directory and initialize the dependencies:

```bash
cd src/ai/saris
uv sync
```

This command will:
- Create a virtual environment
- Install all dependencies from `pyproject.toml`
- Generate/update `requirements.txt` with resolved dependencies

### 3. Activate the Virtual Environment

To activate the virtual environment:

```bash
uv shell
```
On windows
```powershell
.venv\Scripts\activate 
```

### Installing Additional Dependencies

To add new dependencies:

```bash
uv add package-name
```

For development dependencies:

```bash
uv add --dev package-name
```

### Updating Dependencies

To update all dependencies:

```bash
uv sync --upgrade
```

### Running Tests

```bash
uv run python -m pytest
```

## Development

### Running ADK Application Locally

To run the Saris ADK application locally, follow these steps:

#### 1. Set up Google Cloud Authentication

First, ensure you have Google Cloud authentication set up:

```bash
# Install Google Cloud CLI if not already installed
# https://cloud.google.com/sdk/docs/install

# Authenticate with Google Cloud
gcloud auth login

# Set your project ID
gcloud config set project YOUR_PROJECT_ID

# Create application default credentials
gcloud auth application-default login
```

#### 2. Configure Environment Variables

Create a `.env` file in the project using the `.env_template file`:
Add the environment variables to your `.env` file:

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

#### 3. Run the ADK Application

Start the ADK application locally:

Activate virtual environment (if not already activated)

```bash

uv shell
```

On windows
```powershell
.venv\Scripts\activate 
```

Run the ADK application in a web interface

```bash
adk web
```

Once running, the ADK application will typically be available at:
- **Local URL**: `http://localhost:8080`
- **Agent UI**: `http://localhost:8080/agent`

#### 6. Debugging

To run with debugging enabled:

```bash
# Run with debug logging
adk run agent.py --log-level=DEBUG
```

