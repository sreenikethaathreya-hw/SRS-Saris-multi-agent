# Libraries
import os
from google.adk import tools
from pydantic import BaseModel, Field
from google.adk.agents import LlmAgent, SequentialAgent, ParallelAgent, sequential_agent
from google.adk.tools import google_search, FunctionTool
from google.adk.tools.agent_tool import AgentTool
from google.adk.sessions import DatabaseSessionService
from .tools.egnyte_search_tool import egnyte_search_tool
from .tools.apto_tools import apto_search_tool, apto_fields_all_search_tool
from .tools.office365_tools import office365_search_tool
from .tools.base_kb_rag_tools import query_rag_corpus_tool
from .tools.utils import saris_utils
from .tools.egnyte_download_tool import egnyte_download_tool
from google.adk.artifacts import InMemoryArtifactService
from google.adk.runners import Runner
from google.adk.sessions import InMemorySessionService
from google.adk.tools.agent_tool import AgentTool
from google.adk.apps.app import App, EventsCompactionConfig
from google.adk.apps.llm_event_summarizer import LlmEventSummarizer
from google.adk.models import Gemini
from google.adk.agents.context_cache_config import ContextCacheConfig
from google.genai import types

apto_schema = ""

### INITIALIZATION OF LOCAL VARIABLES AND TOOLS ###
try:
    from dotenv import load_dotenv
    # Note: the load_dotenv function is used to load a .env file when testing locally, in the cloud run environment, the environment variables are set automatically by the deployment pipeline.
    load_dotenv()

    utils = saris_utils()
    APTO_SCHEMA = utils.get_apto_schema()
    APTO_OBJ_SCHEMA = utils.get_apto_obj_schema()

    MODEL_NAME_FLASH = os.getenv("GOOGLE_GENAI_FLASH_MODEL", "gemini-2.5-flash-lite")
    MODEL_NAME_PRO = os.getenv("GOOGLE_GENAI_MODEL", "gemini-2.5-pro")
    APTO_URL = os.getenv("APTO_URL")
except ImportError:
    print("Error: dotenv not found. Ensure GCP API key is set properly.")
    MODEL_NAME_FLASH = "gemini-2.5-flash-lite"
    MODEL_NAME_PRO = "gemini-2.5-pro"

### TOOLS DEFINITIONS###

# Create Egnyte Search Tool
egnyte_search_tool = FunctionTool(egnyte_search_tool)
egnyte_download_tool = FunctionTool(egnyte_download_tool)

# Apto search tool
apto_search_tool = FunctionTool(apto_search_tool)
apto_fields_all_search_tool = FunctionTool(apto_fields_all_search_tool)
apto_today_date_tool = FunctionTool(utils.get_today_date)

# Office 365 search tool
office365_search_tool = FunctionTool(office365_search_tool)

# Saris knowledge base tools
query_rag_corpus_tool = FunctionTool(query_rag_corpus_tool)

# Import instructions from agent_instructions.py
from .agent_instructions import (
    SARIS_RESEARCH_AGENT_INSTRUCTIONS,
    SARIS_MAIN_AGENT_INSTRUCTIONS,
    SARIS_EGNYTE_AGENT_INSTRUCTIONS,
    SARIS_APTO_AGENT_INSTRUCTIONS,
    SARIS_OFFICE365_AGENT_INSTRUCTIONS,
    SARIS_KB_AGENT_INSTRUCTIONS,
)

# from .test_instructions import SARIS_MAIN_AGENT_INSTRUCTIONS

class Source(BaseModel):
    """A piece of information retrieved by a sub agent used to answer the user's question."""

    name: str = Field(description="The name or title of the source")
    snippet: str = Field(description="The relevant snippet or excerpt from the source")
    url: str = Field(description="The URL or location of the source")
    type: str = Field(
        description="The type of source (e.g., 'document', 'web', 'apto', 'email', 'knowledge base')"
    )
    sub_agent: str = Field(description="The sub agent that returned the source")
class SubAgentOutput(BaseModel):
    """Output schema for the sub agent, containing the answer to the user query and the sources used to answer the user's question."""
    message: str = Field(description="Answer to the user query from the sub agent")
    sources: list[Source] = Field(
        description="The sources used to answer the user's question",
        default_factory=list,
    )
    error: str = Field(
        description="Error message if the process was not successful or the sub agent was unable to answer the user's question with his informations", default=""
    )
class SarisOutput(BaseModel):
    """Output schema for the Saris agent, containing the concatenated response from all sub agents invoked."""

    id: str = Field(description="The id of the event in ADK",default="None")
    message: str = Field(description="The message to be returned to the user",default="I am sorry, but I was not able to answer your request, please try again.")
    sources: list[Source] = Field(
        description="The sources used to answer the user's question",
        default_factory=list,
    )
    error: str = Field(
        description="The error message to be returned to the user", default=""
    )


SARIS_APTO_AGENT_INSTRUCTIONS = SARIS_APTO_AGENT_INSTRUCTIONS.format(
    apto_schema=APTO_SCHEMA, obj_apto_schema=APTO_OBJ_SCHEMA, apto_url=APTO_URL
)

# Create Saris internet research Agent
saris_research_agent = LlmAgent(
    name="Saris_Research",
    model=MODEL_NAME_FLASH,
    instruction=f"{SARIS_RESEARCH_AGENT_INSTRUCTIONS}",
    tools=[google_search], 
    output_key="saris_research_output",
)

# Create Saris Egnyte Agent
saris_egnyte_agent = LlmAgent(
    name="Saris_Egnyte",
    model=MODEL_NAME_PRO,
    instruction=f"{SARIS_EGNYTE_AGENT_INSTRUCTIONS}",
    tools=[egnyte_search_tool, egnyte_download_tool],
    output_key="saris_egnyte_output",
    output_schema=SubAgentOutput,
)

# Create Saris Apto Agent
saris_apto_agent = LlmAgent(
    name="Saris_Apto",
    model=MODEL_NAME_PRO,
    instruction=f"{SARIS_APTO_AGENT_INSTRUCTIONS}",
    tools=[apto_search_tool, apto_fields_all_search_tool, apto_today_date_tool],
    output_key="saris_apto_output",
    output_schema=SubAgentOutput,
)


# Create Saris Office 365 Agent
saris_office365_agent = LlmAgent(
    name="Saris_Office365",
    model=MODEL_NAME_PRO,
    instruction=f"{SARIS_OFFICE365_AGENT_INSTRUCTIONS}",
    tools=[office365_search_tool],
    output_key="saris_office365_output",
    output_schema=SubAgentOutput,
)


saris_knowledge_base_agent = LlmAgent(
    name="Saris_Knowledge_Base",
    model=MODEL_NAME_PRO,
    description="Agent for managing and searching Vertex AI RAG corpora and GCS buckets",
    instruction=f"{SARIS_KB_AGENT_INSTRUCTIONS}",
    tools=[query_rag_corpus_tool],
    output_key="saris_kb_output",
    output_schema=SubAgentOutput,
)

# Saris root agent
root_agent = LlmAgent(
    name="saris",
    model=MODEL_NAME_PRO,
    instruction=f"{SARIS_MAIN_AGENT_INSTRUCTIONS}",
    tools=[
        AgentTool(saris_research_agent),
        AgentTool(saris_egnyte_agent),
        AgentTool(saris_apto_agent),
        AgentTool(saris_office365_agent),
        AgentTool(saris_knowledge_base_agent),
    ],
    output_schema=SarisOutput,
)

# 2. Create a summarizer with a specific model for compaction.
# This model will be used to summarize the events.
compaction_summarizer = LlmEventSummarizer(
    llm=Gemini(
        model=MODEL_NAME_FLASH
    )  # Or another flash model - as it need to be fast and cheap (to be parameterized)
)

# 3. Create an App instance, passing in Events Compaction config for context compaction.
saris_app = App(
    name="saris",
    root_agent=root_agent,
    events_compaction_config=EventsCompactionConfig(
        compaction_interval=4, overlap_size=1, summarizer=compaction_summarizer
    ),
    context_cache_config=ContextCacheConfig(
        cache_intervals=10,  # refresh cache every 10 invocations
        ttl_seconds=1800,  # 30 min TTL
        min_tokens=1024,
    ),
)

# 4. Export the app for use in the main.py file. The deployment tools will discover this.
app = saris_app
