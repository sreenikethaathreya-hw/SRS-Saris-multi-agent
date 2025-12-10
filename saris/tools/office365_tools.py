"""
Microsoft Graph API Tools for Office 365 Integration

This module provides tools for searching and retrieving messages
from Office 365 using Microsoft Graph API.
"""

import os
import json
import requests
from typing import Dict, List, Optional, Any
from datetime import datetime, timedelta
import logging
from .utils import saris_utils
from google.adk.tools import ToolContext
from google.adk.agents.callback_context import CallbackContext

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Global variables (previously instance variables)
BASE_URL = "https://graph.microsoft.com/v1.0"
ACCESS_TOKEN = None
TOKEN_EXPIRES_AT = None
SERVICE_NAME = os.getenv('O365_SERVICE_NAME','o365')





def get_office365_token_for_user(tool_context: ToolContext) -> str:
    """
    Get Microsoft Graph API access token for a specific user using the utils library.
        
    Returns:
        str: Access token for Microsoft Graph API
        
    Raises:
        ValueError: If authentication fails or user_id is invalid
    """
    try:
        # Initialize utils instance
        utils = saris_utils()
        
        user_id = tool_context.state.get("user_id") # User ID is often available in session state
 
        # Use the utils library to get the token
        logger.info(f"Getting token for user {user_id}")
        token = utils.get_token(SERVICE_NAME, user_id)
        
        if not token:
            raise ValueError("No token received from utils library")
            
        return token
        
    except Exception as e:
        logger.error(f"Failed to get Office 365 token for user: {str(e)}")
        raise ValueError(f"Failed to get Office 365 token: {str(e)}")



        


def get_headers( tool_context: ToolContext = None) -> Dict[str, str]:
    """
    Get headers for Microsoft Graph API requests.
    Args:
        tool_context: Context object provided by the ADK framework.
    
    Returns:
        Dictionary containing Authorization header
    """
    headers = {
        "Authorization": None,
        "Content-Type": "application/json"
    }
    access_token = get_office365_token_for_user(tool_context)
    if not access_token:
        raise ValueError("No access token available. Authentication required.")
    headers["Authorization"] = f"Bearer {access_token}"

    return headers

def office365_search_tool(
    keywords: Optional[List[str]] = None, 
    max_results: Optional[int] = 20,
    days_back: Optional[int] = 90,
    tool_context: ToolContext = None
) -> Dict[str, Any]:
    """
    Search for messages containing specific keywords in Office 365 mailbox (Outlook).
    
    Args:
        keywords: Optional List of keywords to search for in messages inf any
        max_results: Optional Maximum number of results to return (default: 20)
        days_back: Optional Number of days to look back for messages (default: 30)
    Returns:
        Dictionary containing search results with message details Ffor the LLM to sumarize and interprete
        
    Example:
        office365_search_tool(["urgent", "meeting"], max_results=20)
    """
    try:
        # Always include body in results, thats the input for the LLM
        include_body = True
        
        # API endpoint for messages
        url = f"{BASE_URL}/me/messages"
        
        # Query parameters - always include body since it's needed for LLM processing
        params = {
            "$top": min(max_results, 100),  # Microsoft Graph limit is 100
            "$select": "id,subject,receivedDateTime,webLink,from,toRecipients,hasAttachments,importance,body"
        }
        # Include search query if there are keywords
        if keywords:
            # Build search query - use simple search syntax for Microsoft Graph API
            search_terms = " ".join(keywords)
            # Build search query - Microsoft Graph API prefers simple search terms
            search_query = search_terms
            params["$search"] = f'"{search_query}"'
        
        headers = get_headers(tool_context = tool_context)
        
        logger.info(f"Office 365 search params: {params}")
        response = requests.get(url, headers=headers, params=params)
        response.raise_for_status()
        
        data = response.json()
        messages = data.get("value", [])
        
        # Process and format results
        results = []
        for message in messages:
            message_info = {
                "id": message.get("id"),
                "subject_or_name": message.get("subject", "No Subject"),
                "received_date": message.get("receivedDateTime"),
                "from": message.get("from", {}).get("emailAddress", {}).get("address", "Unknown"),
                "url": message.get("webLink", "No Link found"),
                "to_recipients": [
                    recipient.get("emailAddress", {}).get("address", "Unknown")
                    for recipient in message.get("toRecipients", [])
                ],
                "has_attachments": message.get("hasAttachments", False),
                "importance": message.get("importance", "normal"),
                "keywords_found": [kw for kw in (keywords or []) if kw.lower() in message.get("subject", "").lower()],
                "type": "email"
            }
            
            if include_body and "body" in message:
                message_info["body"] = message["body"].get("content", "")
            
            results.append(message_info)
        
        return {
            "success": True,
            "total_results": len(results),
            "search_keywords": keywords,
            "search_period_days": days_back,
            "messages": results
        }
        
    except requests.RequestException as e:
        logger.error(f"API request failed: {str(e)}")
        return {
            "success": False,
            "error": f"API request failed: {str(e)}",
            "results": []
        }
    except ValueError as e:
        logger.error(f"Configuration error: {str(e)}")
        return {
            "success": False,
            "error": f"Configuration error: {str(e)}",
            "results": []
        }
    except Exception as e:
        logger.error(f"Unexpected error: {str(e)}")
        return {
            "success": False,
            "error": f"Unexpected error: {str(e)}",
            "results": []
        }
