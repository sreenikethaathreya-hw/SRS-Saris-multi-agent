import os
import urllib
from urllib.parse import quote
import logging
import requests
from google.adk.tools import ToolContext
from .utils import saris_utils

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Global variables (previously instance variables)
SERVICE_NAME = os.getenv("EGNYTE_SERVICE_NAME", "egnyte")
EGNYTE_URL = os.getenv("EGNYTE_URL")


def get_egnyte_token_for_user(tool_context: ToolContext):
    """
    Get Egnyte access token for a specific user using the utils library.

    Returns:
        str: Access token for Egnyte

    Raises:
        ValueError: If authentication fails or user_id is invalid
    """
    try:
        # Initialize utils instance
        utils = saris_utils()
        user_id = tool_context.state.get(
            "user_id"
        )  # User ID is often available in session state


        # Use the utils library to get the token
        logger.info(f"Getting token for user {user_id}")
        token = utils.get_token(SERVICE_NAME, user_id)

        if not token:
            raise ValueError("No token received from utils library")

        return token

    except Exception as e:
        logger.error(f"Failed to get Egnyte token for user: {str(e)}")
        raise ValueError(f"Failed to get Egnyte token: {str(e)}")

def egnyte_search_tool(query: str, tool_context: ToolContext) -> dict:
    """
    Search for files in Egnyte using the provided query.

    Args:
        query: The search query to find files in Egnyte

    Note for Args "Query":
        Egnyte's search function is very word sensitive. This means that if you put a word out of order or not present in the file name, you will not get any results.
        To fix this, only choose the most important keyword to search for the file. Its better to find multiple files with the same keyword than to not find any files.
        For example, if the user wants to find a file named something like "People Ops Contractor Handbook LATAM", your searching options are:
            "People"
            "Ops"
            "Contractor"
            "Handbook"
            "LATAM"
        Avoid keywords such as: the, a, an, and, or, but, etc (words that are not important to the file name).
        Finally, the Egnyte's search system only works for keywords longer than 3 characters and smaller than 100.
        If the user gives you a file name, do not request for a keyword, you must be the one who sets the keyword.

    Returns:
        A dictionary containing search results with file names as keys and
        path/snippet information as values, return the list of results in a markdown list.
    """
    try:
        token = get_egnyte_token_for_user(tool_context)

        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {token}",
        }

        payload = {"offset": 0, "count": 20, "query": query}

        search_url = f"{EGNYTE_URL}/pubapi/v2/search"
        response = requests.post(search_url, json=payload, headers=headers)

        response.raise_for_status()  # Raise an exception for bad status codes
        search = response.json()

        # Check if the response has the expected structure
        if "results" not in search:
            return {
                "error": "Unexpected response format from Egnyte API: missing 'results' field"
            }

        # From the JSON response, extract the name, path, and snippet as a dictionary
        results = search["results"]

        if not results:
            return {"message": "No search results found", "query": query}

        results_dict = {}
        for result in results:
            # Skip results without a name field
            if "name" not in result:
                continue

            # Get the path and URL encode it
            file_path = result.get("path", "")
            encoded_path = quote(file_path)

            # Construct the full URL
            full_url = f"{EGNYTE_URL}/navigate/path{encoded_path}"
            name = result["name"]


            results_dict[result["name"]] = {
                "path": f"{file_path}  ",
                "snippet": f"{result.get('snippet', '')}  ",
                "entry_id": f"{result.get('entry_id', '')}  ",
                "last_modified": f"{result.get('last_modified', '')}  ",
                "filename_hyperlink": f"{full_url} "
                "download_path:"
                f"{file_path + '/' + urllib.parse.quote(name)}",
            }

        return results_dict
    except requests.RequestException as e:
        return {"error": f"Failed to search files: {str(e)}"}
    except KeyError as e:
        return {"error": f"Unexpected response format from Egnyte API: {str(e)}"}
    except Exception as e:
        return {"error": f"Unexpected error during search: {str(e)}"}


# print(egnyte_search("handbook"))


def egnyte_ai_ask(
    entry_id: str,
    question: str,
    include_citations: bool = False,
    chat_history: dict = {},
    tool_context: ToolContext = None,
) -> dict:
    """
    Use this tool to answer a specific question about the content of a document stored in Egnyte.

    When to use:
        - Use this tool **whenever the user asks a specific question about a known document**.
        - Only use if the `entry_id` is available or has been previously retrieved (via egnyte_search_tool function).
        - Use this tool to provide document-based answers grounded in the actual file content.

    When NOT to use:
        - Do not use this tool for general questions unrelated to specific documents.
        - If the user has not specified a document or context, avoid calling this tool.

    Inputs:
        - entry_id (str, required): The unique ID of the specific file version in Egnyte. This must be known beforehand (via egnyte_search_tool function).
        - question (str, required): A **clear and specific question** about the file's contents.
        - include_citations (bool, optional): If True, return citations or source references for the answer.
        - chat_history (dict, optional): Context from previous interactions; useful for maintaining conversation continuity.

    Output:
        - Returns a dictionary containing a concise, AI-generated answer to the question, optionally with citations.

     Example usage:
        "What are the main findings in the financial report?"
        "Summarize the legal risks mentioned in the contract."
    """
    try:
        url = f"{EGNYTE_URL}/pubapi/v1/ai/document/{entry_id}/ask"

        token = get_egnyte_token_for_user(tool_context)
        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {token}",
        }

        payload = {"question": question, "includeCitations": include_citations}

        if chat_history and len(chat_history) > 0:
            payload["chatHistory"] = chat_history
        else:
            # Default empty chat history as shown in the API documentation
            payload["chatHistory"] = {"messages": []}

        response = requests.post(url, json=payload, headers=headers)
        response.raise_for_status()  # Raise an exception for bad status codes

        # Parse the response and return a structured dictionary
        answer_data = response.json()

        # Return a structured dictionary format compatible with ADK
        return {
            "success": True,
            "answer": answer_data.get("answer", ""),
            "citations": answer_data.get("citations", []) if include_citations else [],
            "entry_id": entry_id,
            "question": question,
            "raw_response": answer_data,  # Include the full response for debugging
        }

    except requests.RequestException as e:
        return {
            "success": False,
            "error": f"Failed to get AI answer: {str(e)}",
            "entry_id": entry_id,
            "question": question,
        }
    except ValueError as e:
        return {
            "success": False,
            "error": f"Invalid response format: {str(e)}",
            "entry_id": entry_id,
            "question": question,
        }


# print(egnyte_ai_ask("2c0d4d7d-76b5-4df6-9ee7-b5e1434b18fa", "What is the purpose of this document?"))
