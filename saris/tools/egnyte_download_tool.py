import asyncio
import aiohttp
from typing import AsyncGenerator
import os
import io
import mimetypes
from google.adk.tools import FunctionTool
from google.adk.tools.tool_context import ToolContext
import google.genai.types as types
from .egnyte_search_tool import get_egnyte_token_for_user

url = os.getenv('EGNYTE_URL')
domain = os.getenv('EGNYTE_DOMAIN')

async def download_egnyte_file_stream(
    session: aiohttp.ClientSession,
    domain: str,
    token: str,
    file_path: str
) -> AsyncGenerator[bytes, None]:
    """
    Asynchronously downloads a file from Egnyte and yields its content in chunks.

    Args:
        session: An active aiohttp.ClientSession.
        domain: The Egnyte domain (e.g., 'your-company.egnyte.com').
        token: The OAuth 2.0 bearer token.
        file_path: The absolute, URL-encoded path to the file.

    Yields:
        Chunks of the file content as bytes.

    Raises:
        aiohttp.ClientResponseError: If the server returns a 4xx or 5xx status.
    """

    api_url = f"{url}/pubapi/v1/fs-content{file_path}"
    headers = {"Authorization": f"Bearer {token}"}

    try:
        async with session.get(api_url, headers=headers) as response:
            # Raise an exception for bad status codes (400 or higher)
            response.raise_for_status()

            # Stream the response content in chunks to handle large files
            # without consuming excessive memory.
            async for chunk in response.content.iter_chunked(8192):
                yield chunk

    except aiohttp.ClientError as e:
        # Catch potential connection errors or bad responses and re-raise
        # with more context for better debugging.
        print(f"Error downloading file from Egnyte: {e}")
        raise

async def stream_to_bytesio(
    stream: AsyncGenerator[bytes, None]
) -> io.BytesIO:
    """
    Consumes an asynchronous byte stream and writes its content into an
    in-memory io.BytesIO buffer.
    """
    buffer = io.BytesIO()
    async for chunk in stream:
        buffer.write(chunk)
    
    # Rewind the buffer to the beginning so it can be read from the start.
    buffer.seek(0)
    return buffer

async def egnyte_download_tool(
    tool_context: ToolContext,
    egnyte_file_path: str
) -> dict:
    """
    Downloads a file from a specified path in Egnyte and saves it as an
    artifact in the current conversation session.

    Args:
        tool_context: The context object provided by the ADK framework.
        egnyte_file_path: The full, absolute path to the file in Egnyte
                          (e.g., /Shared/Reports/Q1_Analysis.pdf).
    
    Returns:
        A dictionary indicating the status of the operation.
    """
    if not domain:
        return {
            "status": "error",
            "message": "Egnyte domain is not configured."
        }
    
    # Get token dynamically
    try:
        token = get_egnyte_token_for_user(tool_context)
    except Exception as e:
        return {
            "status": "error",
            "message": f"Failed to retrieve Egnyte token: {str(e)}"
        }

    try:
        # 1. Download File using our async client
        # An aiohttp.ClientSession should be managed for the application's lifecycle.
        # For simplicity here, we create it on-demand. In a real app, reuse a session.
        async with aiohttp.ClientSession() as session:
            file_stream = download_egnyte_file_stream(
                session, domain, token, egnyte_file_path
            )
            
            # 2. Aggregate stream into an in-memory buffer
            file_buffer = await stream_to_bytesio(file_stream)
            file_bytes = file_buffer.getvalue()

        if not file_bytes:
            return {"status": "error", "message": "Downloaded file is empty."}

        # 3. Determine MIME Type from the filename
        # This is a best practice for ensuring the artifact is correctly typed.
        mime_type, _ = mimetypes.guess_type(egnyte_file_path)
        if mime_type is None:
            mime_type = "application/octet-stream" # Default binary type

        # 4. Create the ADK Artifact (types.Part)
        artifact_part = types.Part.from_bytes(data=file_bytes, mime_type=mime_type)

        # 5. Save the Artifact using the ToolContext
        # The filename used here will be the key to retrieve the artifact later.
        # We use the original Egnyte path as the filename for clarity.
        version = await tool_context.save_artifact(
            filename=egnyte_file_path,
            artifact=artifact_part
        )
        
        # 6. Return a success status
        return {
            "status": "success",
            "message": f"File '{egnyte_file_path}' downloaded and saved as artifact.",
            "filename": egnyte_file_path,
            "version": version,
            "size_bytes": len(file_bytes)
        }

    except aiohttp.ClientResponseError as e:
        return {
            "status": "error",
            "message": f"Failed to download file from Egnyte. Status: {e.status}. Message: {e.message}"
        }
    except Exception as e:
        return {
            "status": "error",
            "message": f"An unexpected error occurred: {str(e)}"
        }