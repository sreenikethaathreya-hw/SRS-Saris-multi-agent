import os
import uvicorn
from google.adk.cli.fast_api import get_fast_api_app
from saris.tools.SQLPGHelper import PostgreSQLConnector
# from google.adk.apps.app import EventsCompactionConfig
from dotenv import load_dotenv


# Loading environment information
load_dotenv()

TRACE_TO_CLOUD=True
db_helper = PostgreSQLConnector()
# Get the directory where main.py is located
AGENT_DIR = os.path.dirname(os.path.abspath(__file__))
# Example session service URI (e.g., SQLite)
# SESSION_SERVICE_URI = "sqlite:///./dev-saris-local.db"
# Use this for PostgreSQL on Cloud SQL
SESSION_SERVICE_URI = db_helper.getconn_string()
# SESSION_SERVICE_PARAMS = {
#    **db_helper.default_conn_params
# }
# Example allowed origins for CORS
ALLOWED_ORIGINS = ["*"]
# Set web=True if you intend to serve a web interface, False otherwise
SERVE_WEB_INTERFACE = True

# Google cloud storage artifact service URI
# ARTIFACT_SERVICE_URI = f"gs://{os.getenv('SARIS_ARTIFACT_BUCKET')}"
# print(f"Artifact service URI: {ARTIFACT_SERVICE_URI}")
# Call the function to get the FastAPI app instance
# Ensure the agent directory name ('capital_agent') matches your agent folder
app = get_fast_api_app(
    agents_dir=AGENT_DIR,
    session_service_uri=SESSION_SERVICE_URI,
    # artifact_service_uri=ARTIFACT_SERVICE_URI,
    # session_db_kwargs=SESSION_SERVICE_PARAMS,
    allow_origins=ALLOWED_ORIGINS,
    web=SERVE_WEB_INTERFACE,
    otel_to_cloud=TRACE_TO_CLOUD
)
app.description = "API for interacting with the Agent saris-agent"

# You can add more FastAPI routes or configurations below if needed
# Example:
# @app.get("/hello")
# async def read_root():
#     return {"Hello": "World"}

if __name__ == "__main__":
    # Use the PORT environment variable provided by Cloud Run, defaulting to 8080
    uvicorn.run(app, host="0.0.0.0", port=int(os.environ.get("PORT", 8080)))
