import re
import requests
import os
import urllib
import logging
from typing import List
from datetime import datetime, timezone
from google.adk.tools import ToolContext
from .utils import saris_utils

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Global variables (previously instance variables)
SERVICE_NAME = os.getenv("APTO_SERVICE_NAME", "apto")

apto_version = os.getenv("APTO_VERSION")
apto_endpoint = os.getenv("APTO_ENDPOINT")

def get_apto_token_for_user(tool_context: ToolContext) -> str:
    """
    Get Apto access token for a specific user using the utils library.
    
    Args:
        tool_context: The context object provided by the ADK framework.

    Returns:
        str: Access token for Apto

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
        logger.error(f"Failed to get Apto token for user: {str(e)}")
        raise ValueError(f"Failed to get Apto token: {str(e)}")




def apto_search_tool(soql_query: str, cols: List[str], tool_context: ToolContext) -> dict:
    """
    APTO_SEARCH TOOL STRUCTURE
    The tool requires two parameters:

    1. soql_query
        - This is an SOQL query that searches the Apto (Salesforce) objects and fields.
        - The query must be a valid SOQL query, otherwise the tool will return an error.
        - You must send the query using the format: r"[SOQL QUERY]"
        - Be careful with variables that use apostrophes, you must use [literal backslash character]'character'. For example: 'Apparel and Fashion - Women[backslash character]'s'
        - Example: r"SELECT Name, BillingState FROM Account WHERE Type__c = 'Apparel and Fashion - Women[backslash character]'s' AND (BillingState = 'CA' OR BillingState = 'California')"
        - **Note**: do not use [backslash character] in the literal sense. It means replace it with the ASCII character 92.
    2. cols
        - This is a list of strings that contains the fields to be returned in the response (fields from the objects).
        - You must include cols that provide useful information to the user or to yourself for context.
        - cols = The SELECT fields from the SOQL query.
        - Example: ['Name','BillingState']

    Return values
        - total_size: The total number of records that match the query. This is useful when the user asks for a specific number of records quickly.
        - records: A list of dictionaries, each containing the values for the fields in the cols parameter.
    """
    try:
        # Ensure everything before 'SELECT' is cleared, so the string starts with 'SELECT ...'
        match = re.match(r"(?is)\bselect\b", soql_query)
        if match:
            soql_query = soql_query[match.start() :].strip()

        logger.info(f"Apto SOQL search query: {soql_query}")
        soql_query_encoded = urllib.parse.quote(soql_query)
        url = f"https://{apto_endpoint}/services/data/v{apto_version}/query/?q={soql_query_encoded}"
        logger.info(f"Apto search url: {url}")
        token = get_apto_token_for_user(tool_context)
        logger.info(f"Apto search token: {token}")
        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {token}",
            "Accept": "*/*",
        }

        response = requests.get(url, headers=headers)
        response.raise_for_status()  # Raise an exception for bad status codes
        search = response.json()

        logger.info(f"Apto search response: {search}")

        # From the JSON response, extract the records
        results = search["records"]
        total_size = search["totalSize"]

        if not results:
            return {"message": "No search results found", "query": soql_query}

        # List to store records
        all_records = []

        # Iterate each record and create a dictionary for each
        for record in results:
            record_dict = {}
            for col in cols:
                record_dict[col] = record.get(col, "")
            all_records.append(record_dict)

        return {"total_size": total_size, "records": all_records}

    except requests.RequestException as e:
        logger.error(f"Failed to search files: {str(e)}")
        return {"error": f"Failed to search files: {str(e)}"}
    except KeyError as e:
        logger.error(f"Unexpected refsponse format from Apto API: {str(e)}")
        return {"error": f"Unexpected refsponse format from Apto API: {str(e)}"}
    except Exception as e:
        logger.error(f"Unexpected error during search: {str(e)}")
        return {"error": f"Unexpected error during search: {str(e)}"}


def apto_fields_all_search_tool(soql_query: str, tool_context: ToolContext) -> dict:
    """
    APTO_FIELDS_ALL_SEARCH TOOL STRUCTURE
    The tool requires one parameter: SELECT FIELDS(ALL) FROM [object] WHERE [conditions (optional)] LIMIT [number of records]

    Return values
        - total_size: The total number of records that match the query. This is useful when the user asks for a specific number of records quickly.
        - records: A list of dictionaries, each containing all available fields from the objects.
        - Note: Nested objects (like 'attributes') are preserved as-is in the response.
    """
    try:
        # Ensure everything before 'SELECT' is cleared, so the string starts with 'SELECT ...'
        match = re.match(r"(?is)\bselect\b", soql_query)
        if match:
            soql_query = soql_query[match.start() :].strip()

        logger.info(f"Apto SOQL search query: {soql_query}")
        soql_query_encoded = urllib.parse.quote(soql_query)
        url = f"https://{apto_endpoint}/services/data/v{apto_version}/query/?q={soql_query_encoded}"
        token = get_apto_token_for_user(tool_context)
        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {token}",
            "Accept": "*/*",
        }

        response = requests.get(url, headers=headers)
        response.raise_for_status()  # Raise an exception for bad status codes
        search = response.json()

        # From the JSON response, extract the records
        results = search["records"]
        total_size = search["totalSize"]

        if not results:
            return {"message": "No search results found", "query": soql_query}

        # Return all fields from each record as-is, preserving nested objects
        # This includes fields like 'attributes' with their sub-categories
        all_records = []
        for record in results:
            # Create a copy of the record to preserve all fields including nested objects
            record_dict = dict(record)
            all_records.append(record_dict)

        return {"total_size": total_size, "records": all_records}

    except requests.RequestException as e:
        return {"error": f"Failed to search files: {str(e)}"}
    except KeyError as e:
        return {"error": f"Unexpected response format from Apto API: {str(e)}"}
    except Exception as e:
        return {"error": f"Unexpected error during search: {str(e)}"}

