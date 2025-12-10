"""
RAG Corpus Management Tools for Vertex AI using ADK function tools pattern.

RAG Corpus Management:
1. Create a new RAG corpus
2. Update an existing RAG corpus
3. List all RAG corpora
4. Get details of a specific RAG corpus
5. Delete a RAG corpus

RAG File Management (within a corpus):
6. Upload RAG files
7. List RAG files
8. Get RAG file details
9. Delete RAG files
10. Query RAG files
"""

import vertexai
from vertexai.preview import rag
from google.adk.tools import FunctionTool
from typing import Dict, Optional, Any
from .utils import saris_utils
import logging
import os

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

util = saris_utils()
PROJECT_ID = util.config["project_id"]
LOCATION = util.config["kb"]["rag_location"]
RAG_DEFAULT_EMBEDDING_MODEL = util.config["kb"]["rag_default_embedding_model"]
RAG_DEFAULT_TOP_K = util.config["kb"]["rag_default_top_k"]
RAG_DEFAULT_SEARCH_TOP_K = util.config["kb"]["rag_default_search_top_k"]
RAG_DEFAULT_VECTOR_DISTANCE_THRESHOLD = util.config["kb"][
    "rag_default_vector_distance_threshold"
]
RAG_DEFAULT_PAGE_SIZE = util.config["kb"]["rag_default_page_size"]
RAG_CORPUS_ID = util.config["kb"]["rag_corpus_id"]
# Initialize Vertex AI API
vertexai.init(project=PROJECT_ID, location=LOCATION)
logger.info(
    f"Initialized Vertex AI API for project {PROJECT_ID} and location {LOCATION}"
)


# RAG File Management Functions
def list_rag_files(
    corpus_id: str, page_size: Optional[int] = None, page_token: Optional[str] = None
) -> Dict[str, Any]:
    """
    Lists all RAG files in a corpus.

    Args:
        corpus_id: The ID of the corpus to list files from
        page_size: Maximum number of files to return (default: 50)
        page_token: Token for pagination

    Returns:
        A dictionary containing the list of files:
        - status: "success" or "error"
        - corpus_id: The ID of the corpus
        - files: List of file objects
        - count: Number of files found
        - next_page_token: Token for the next page (if any)
        - error_message: Present only if an error occurred
    """
    if page_size is None:
        page_size = RAG_DEFAULT_PAGE_SIZE
    try:
        # Construct full corpus name
        corpus_name = (
            f"projects/{PROJECT_ID}/locations/{LOCATION}/ragCorpora/{corpus_id}"
        )

        # List files
        response = rag.list_files(
            corpus_name=corpus_name, page_size=page_size, page_token=page_token
        )

        # Process files
        files = []
        for file in response.rag_files:
            file_id = file.name.split("/")[-1]
            files.append(
                {
                    "id": file_id,
                    "name": file.name,
                    "display_name": file.display_name
                    if hasattr(file, "display_name")
                    else None,
                    "description": file.description
                    if hasattr(file, "description")
                    else None,
                    "source_uri": file.source_uri
                    if hasattr(file, "source_uri")
                    else None,
                    "create_time": str(file.create_time)
                    if hasattr(file, "create_time")
                    else None,
                    "update_time": str(file.update_time)
                    if hasattr(file, "update_time")
                    else None,
                }
            )

        return {
            "status": "success",
            "corpus_id": corpus_id,
            "files": files,
            "count": len(files),
            "next_page_token": response.next_page_token
            if hasattr(response, "next_page_token")
            else None,
            "message": f"Found {len(files)} file(s) in corpus '{corpus_id}'",
        }
    except Exception as e:
        return {
            "status": "error",
            "corpus_id": corpus_id,
            "error_message": str(e),
            "message": f"Failed to list files: {str(e)}",
        }


def get_rag_file(corpus_id: str, file_id: str) -> Dict[str, Any]:
    """
    Gets details of a specific RAG file in a corpus.

    Args:
        corpus_id: The ID of the corpus
        file_id: The ID of the file to get

    Returns:
        A dictionary containing the file details:
        - status: "success" or "error"
        - corpus_id: The ID of the corpus
        - file: Detailed information about the file
        - error_message: Present only if an error occurred
    """
    try:
        # Construct full file name
        file_name = f"projects/{PROJECT_ID}/locations/{LOCATION}/ragCorpora/{corpus_id}/ragFiles/{file_id}"

        # Get the file
        file = rag.get_file(name=file_name)

        # Extract file details
        file_details = {
            "id": file_id,
            "name": file.name,
            "display_name": file.display_name
            if hasattr(file, "display_name")
            else None,
            "description": file.description if hasattr(file, "description") else None,
            "source_uri": file.source_uri if hasattr(file, "source_uri") else None,
            "public_url": file.public_url if hasattr(file, "public_url") else None,
            "create_time": str(file.create_time)
            if hasattr(file, "create_time")
            else None,
            "update_time": str(file.update_time)
            if hasattr(file, "update_time")
            else None,
        }

        # Include raw API response data for transparency
        raw_data = {}
        if hasattr(file, "to_dict"):
            raw_data = file.to_dict()
        elif hasattr(file, "__dict__"):
            raw_data = {k: v for k, v in file.__dict__.items() if not k.startswith("_")}

        if raw_data:
            file_details["raw_api_data"] = raw_data

        return {
            "status": "success",
            "corpus_id": corpus_id,
            "file": file_details,
            "message": f"Successfully retrieved file '{file_id}' from corpus '{corpus_id}'",
        }
    except Exception as e:
        return {
            "status": "error",
            "corpus_id": corpus_id,
            "file_id": file_id,
            "error_message": str(e),
            "message": f"Failed to retrieve file: {str(e)}",
        }


# Function for simple direct corpus querying
def query_rag_corpus_tool(
    query_text: str,
    top_k: Optional[int] = None,
    vector_distance_threshold: Optional[float] = None,
) -> Dict[str, Any]:
    """
    Directly queries a RAG corpus using the Vertex AI RAG API.

    Args:
        corpus_id: The ID of the corpus to query
        query_text: The search query text
        top_k: Maximum number of results to return (default: 10)
        vector_distance_threshold: Threshold for vector similarity (default: 0.5)

    Returns:
        A dictionary containing the query results
    """
    if top_k is None:
        top_k = RAG_DEFAULT_TOP_K
    if vector_distance_threshold is None:
        vector_distance_threshold = RAG_DEFAULT_VECTOR_DISTANCE_THRESHOLD
    try:
        # Construct full corpus resource path
        corpus_path = (
            f"projects/{PROJECT_ID}/locations/{LOCATION}/ragCorpora/{RAG_CORPUS_ID}"
        )

        # Create the resource config
        rag_resource = rag.RagResource(rag_corpus=corpus_path)

        # Configure retrieval parameters
        retrieval_config = rag.RagRetrievalConfig(
            top_k=top_k,
            filter=rag.utils.resources.Filter(
                vector_distance_threshold=vector_distance_threshold
            ),
        )

        # Execute the query directly using the API
        response = rag.retrieval_query(
            rag_resources=[rag_resource],
            text=query_text,
            rag_retrieval_config=retrieval_config,
        )

        # Process the results
        results = []
        if hasattr(response, "contexts"):
            # Handle different response structures
            contexts = response.contexts
            if hasattr(contexts, "contexts"):
                contexts = contexts.contexts

            # Extract text and metadata from each context
            for context in contexts:
                result = {
                    "text": context.text if hasattr(context, "text") else "",
                    "source_uri": context.source_uri
                    if hasattr(context, "source_uri")
                    else None,
                    "public_url": context.public_url
                    if hasattr(context, "public_url")
                    else None,
                    "relevance_score": context.relevance_score
                    if hasattr(context, "relevance_score")
                    else None,
                }
                results.append(result)

        return {
            "status": "success",
            "corpus_id": RAG_CORPUS_ID,
            "results": results,
            "count": len(results),
            "query": query_text,
            "message": f"Found {len(results)} results for query: '{query_text}'",
        }

    except Exception as e:
        return {
            "status": "error",
            "corpus_id": RAG_CORPUS_ID,
            "error_message": str(e),
            "message": f"Failed to query corpus: {str(e)}",
        }
