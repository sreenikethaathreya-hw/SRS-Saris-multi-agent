"""
Utility functions and classes for SARIS AI system.
"""

import os
import configparser
from typing import Dict, Any
from google.cloud import secretmanager, storage
from google.auth.exceptions import DefaultCredentialsError
from google.api_core.exceptions import NotFound, PermissionDenied
import logging
from google.adk.tools import ToolContext
from datetime import datetime, timezone

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class saris_utils:
    """
    A class to manage Google Cloud Secret Manager operations and other utilities.

    This class provides methods to retrieve secrets from Google Secret Manager
    using configuration-based settings and proper error handling.
    """

    def __init__(self):
        """
        Initialize the saris_utils instance.

        Args:
            config_path (str, optional): Path to the configuration file.
                                      If None, will look for config in default locations.
        """
        config_path = os.path.join(os.path.dirname(__file__), "config.ini")
        self.config = self._load_config(config_path)
        # Configure logging

        self.secrets_client = None
        self.storage_client = None
        self._init_secrets_client()
        self._init_storage_client()

    def _init_storage_client(self):
        """Initialize the Google Cloud Storage client."""
        try:
            self.storage_client = storage.Client()
            logger.info("Storage client initialized successfully")
        except DefaultCredentialsError as e:
            logger.error(f"Failed to initialize Storage client: {e}")
            raise

    def _load_config(self, config_path: str) -> Dict[str, Any]:
        """
        Load configuration from config.ini file or environment variables.

        Args:
            config_path (str, optional): Path to the configuration file.

        Returns:
            Dict[str, Any]: Configuration dictionary
        """
        config = {}
        # Override with environment variables if they exist
        config["env"] = os.getenv("ENV_NAME")
        config["region"] = os.getenv("GOOGLE_CLOUD_LOCATION")
        config["project_num"] = os.getenv("GOOGLE_CLOUD_PROJECT_NUMBER")
        config["project_id"] = os.getenv("GOOGLE_CLOUD_PROJECT")
        config["assets_bucket"] = os.getenv("SARIS_ASSETS_BUCKET")
        # Try to load from config file first
        if config_path and os.path.exists(config_path):
            try:
                config_parser = configparser.ConfigParser()
                config_parser.read(config_path)

                # Read from [DEFAULT] section
                if "GLOBAL" in config_parser:
                    global_section = config_parser["GLOBAL"]
                    config["global"] = {}
                    for key, value in global_section.items():
                        config["global"][key] = value
                    if "logging_level" not in config["global"]:
                        config["global"]["logging_level"] = "INFO"
                    logger.info(f"Global configuration loaded")

                # Read from [APTO_ASSETS] section if it exists
                if "APTO_ASSETS" in config_parser:
                    apto_assets_section = config_parser["APTO_ASSETS"]
                    config["apto"] = {}
                    for key, value in apto_assets_section.items():
                        config["apto"][key] = value

                # Read from [SECRETS] section if it exists
                if "SECRETS" in config_parser:
                    secrets_section = config_parser["SECRETS"]
                    config["secrets"] = {}
                    for key, value in secrets_section.items():
                        config["secrets"][key] = value
                    logger.info(f"Secrets configuration loaded")

                if "KNOWLEDGE_BASE" in config_parser:
                    knowledge_base_section = config_parser["KNOWLEDGE_BASE"]
                    config["kb"] = {}
                    for key, value in knowledge_base_section.items():
                        config["kb"][key] = value
                    logger.info(f"Knowledge base configuration loaded")

                if "DB" in config_parser:
                    secrets_section = config_parser["DB"]
                    config["db"] = {}
                    config["db"]["instance_name"] = secrets_section[
                        "DB_INSTANCE_CONNECTION_SECRET"
                    ].format(env=config["env"])
                    config["db"]["db_user_secret"] = secrets_section[
                        "DB_USER_SECRET"
                    ].format(env=config["env"])
                    config["db"]["db_password_secret"] = secrets_section[
                        "DB_PASSWORD_SECRET"
                    ].format(env=config["env"])
                    config["db"]["db_name_secret"] = secrets_section[
                        "DB_NAME_SECRET"
                    ].format(env=config["env"])
                    config["db"]["default_conn_params"] = {
                        "pool_size": int(secrets_section["DB_POOL_SIZE"]),
                        "max_overflow": int(secrets_section["DB_MAX_OVERFLOW"]),
                        "pool_pre_ping": secrets_section["DB_POOL_PRE_PING"].upper()
                        == "TRUE",
                        "pool_recycle": int(secrets_section["DB_POOL_RECYCLE"]),
                    }
                    logger.info(f"Database configuration loaded")

                logger.info(f"All Configuration loaded")

            except (configparser.Error, IOError, ValueError) as e:
                logger.warning(f"Failed to load config from {config_path}: {e}")

        # type casting config values to appropriate types
        config["kb"]["rag_default_top_k"] = (
            int(config["kb"]["rag_default_top_k"])
            if config["kb"]["rag_default_top_k"]
            else 5
        )
        config["kb"]["rag_default_search_top_k"] = (
            int(config["kb"]["rag_default_search_top_k"])
            if config["kb"]["rag_default_search_top_k"]
            else 5
        )
        config["kb"]["rag_default_vector_distance_threshold"] = (
            float(config["kb"]["rag_default_vector_distance_threshold"])
            if config["kb"]["rag_default_vector_distance_threshold"]
            else 0.5
        )
        config["kb"]["rag_default_page_size"] = (
            int(config["kb"]["rag_default_page_size"])
            if config["kb"]["rag_default_page_size"]
            else 10
        )

        return config

    def _init_secrets_client(self):
        """Initialize the Google Cloud Secret Manager client."""
        try:
            self.secrets_client = secretmanager.SecretManagerServiceClient()
            logger.info("Secret Manager client initialized successfully")
        except DefaultCredentialsError as e:
            logger.error(f"Failed to initialize Secret Manager client: {e}")
            raise

    def get_token(self, service_name: str, user_id: str) -> str:
        """
        Retrieve a secret with the auth token for an user from Google Secret Manager.

        Args:
            service_name (str): Name of the service to retrieve the token for
            user_id (str): ID of the user to retrieve the token for

        Returns:
            str: The secret value

        Raises:
            ValueError: If service_name or user_id is empty
            NotFound: If the secret doesn't exist
            PermissionDenied: If access is denied
            Exception: For other errors
        """

        # If user_id is "user", use the default user_id for dev environment, this is usefull for the ADK Web interface to avoid errors
        if (user_id is None or user_id == "user") and self.config["env"] in ["dev", "qa"]:
            user_id = "saris_test_srsre_com"

        if not service_name:
            raise ValueError("Service name and user ID cannot be empty")

        try:
            # Build the resource name
            secret_template = self.config["secrets"]["token_template"]
            logger.info(f"Secret template: {secret_template}")
            resource_name = secret_template.format(
                project_num=self.config["project_num"],
                env=self.config["env"],
                service_name=service_name,
                user_id=user_id,
            )
            logger.info(f"Retrieving secret: {resource_name}")
            # Access the secret version
            response = self.secrets_client.access_secret_version(
                request={"name": resource_name}
            )

            # Decode the secret payload
            secret_value = response.payload.data.decode("UTF-8")
            logger.info(f"Successfully retrieved secret: {resource_name}")

            return secret_value

        except NotFound:
            logger.error(
                f"Token for service '{service_name}' and user '{user_id}' not found in project '{self.config['project_id']}'"
            )
            raise
        except PermissionDenied:
            logger.error(f"Permission denied accessing secret '{resource_name}'")
            raise
        except Exception as e:
            logger.error(f"Error retrieving secret '{resource_name}': {e}")
            raise

    def get_secret(self, secret_name: str, version: str = "latest") -> str:
        """
        Retrieve a secret with the auth token for an user from Google Secret Manager.

        Args:
            secret_name (str): Name of the secret to retrieve
            version (str): Version of the secret to retrieve

        Returns:
            str: The secret value

        Raises:
            ValueError: If service_name or user_id is empty
            NotFound: If the secret doesn't exist
            PermissionDenied: If access is denied
            Exception: For other errors
        """
        if not secret_name or not version:
            raise ValueError("Service name and version cannot be empty")

        try:
            # Build the resource name
            resource_name = f"projects/{self.config['project_num']}/secrets/{secret_name}/versions/{version}"

            logger.info(f"Retrieving secret: {resource_name}")
            # Access the secret version
            response = self.secrets_client.access_secret_version(
                request={"name": resource_name}
            )

            # Decode the secret payload
            secret_value = response.payload.data.decode("UTF-8")
            logger.info(f"Successfully retrieved secret: {resource_name}")

            return secret_value

        except NotFound:
            logger.error(
                f"Token for service '{secret_name}' and version '{version}' not found in project"
            )
            raise
        except PermissionDenied:
            logger.error(f"Permission denied accessing secret '{resource_name}'")
            raise
        except Exception as e:
            logger.error(f"Error retrieving secret '{resource_name}': {e}")

    def _download_blob(self, bucket_name, source_blob_name, destination_file_name):
        """Downloads a blob from the bucket."""
        # The ID of your GCS bucket
        # bucket_name = "your-bucket-name"

        # The ID of your GCS object
        # source_blob_name = "storage-object-name"

        # The path to which the file should be downloaded
        # destination_file_name = "local/path/to/file"

        bucket = self.storage_client.bucket(bucket_name)

        # Construct a client side representation of a blob.
        # Note `Bucket.blob` differs from `Bucket.get_blob` as it doesn't retrieve
        # any content from Google Cloud Storage. As we don't need additional data,
        # using `Bucket.blob` is preferred here.
        blob = bucket.blob(source_blob_name)
        blob.download_to_filename(destination_file_name)

        return destination_file_name

    def _read_blob_content(self, bucket_name, source_blob_name, encoding="utf-8"):
        """
        Reads blob content directly from the bucket without downloading.

        Args:
            bucket_name (str): Name of the GCS bucket
            source_blob_name (str): Name/path of the blob in the bucket
            encoding (str): Text encoding to use when decoding bytes (default: 'utf-8')

        Returns:
            str: The content of the blob as a string
        """
        try:
            bucket = self.storage_client.bucket(bucket_name)
            blob = bucket.blob(source_blob_name)

            # Check if blob exists
            if not blob.exists():
                raise FileNotFoundError(
                    f"Blob {source_blob_name} not found in bucket {bucket_name}"
                )

            # Download the blob content as bytes
            content = blob.download_as_bytes()

            # Decode to string with specified encoding
            return content.decode(encoding)
        except Exception as e:
            logger.error(
                f"Error reading blob content from {bucket_name}/{source_blob_name}: {e}"
            )
            raise

    def get_apto_schema(self):
        """Reads the Apto schema directly from the bucket without downloading."""
        try:
            logger.info(
                f"Reading Apto schema from bucket: {self.config['apto']['schema_location']}"
            )
            # Read the schema content directly from the bucket
            apto_schema = self._read_blob_content(
                self.config["assets_bucket"], self.config["apto"]["schema_location"]
            )
            logger.info(f"Apto schema read successfully")
            return apto_schema
        except Exception as e:
            logger.error(f"Error reading Apto schema from bucket: {e}")
            raise

    def get_apto_obj_schema(self):
        """Reads the Object Apto schema directly from the bucket without downloading."""
        try:
            logger.info(
                f"Reading Apto schema from bucket: {self.config['apto']['obj_schema_location']}"
            )
            # Read the schema content directly from the bucket
            apto_schema = self._read_blob_content(
                self.config["assets_bucket"], self.config["apto"]["obj_schema_location"]
            )
            logger.info(f"Object apto schema read successfully")
            return apto_schema
        except Exception as e:
            logger.error(f"Error reading Apto schema from bucket: {e}")
            raise
    
    def get_today_date(tool_context: ToolContext) -> str:
        """
        Returns today's date as a string in the format YYYY-MM-DD (without hours, minutes, or seconds).

        Args:
            tool_context (ToolContext): Unused, present for agent tool interface compatibility.

        Returns:
            str: Today's date as a string (YYYY-MM-DD).
        """

        return datetime.now(timezone.utc).strftime("%Y-%m-%d")
