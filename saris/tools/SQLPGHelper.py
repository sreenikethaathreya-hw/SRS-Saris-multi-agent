import os
from contextlib import contextmanager
# from typing import List, Dict, Any
from google.cloud.sql.connector import Connector, IPTypes
import pg8000
# import sqlalchemy
# import json
from .utils import saris_utils
class PostgreSQLConnector:
    """
    A class to manage PostgreSQL connections using Google Cloud SQL Connector.
    """

    def __init__(self):
        self.utils = saris_utils()
        config = self.utils.config
        # Get secrets from config
        self.default_conn_params = config['db']['default_conn_params']
        self.instance_connection_name = self.utils.get_secret(config['db']['instance_name'])
        self.db_user = self.utils.get_secret(config['db']['db_user_secret'])
        self.db_pass = self.utils.get_secret(config['db']['db_password_secret'])
        self.db_name = self.utils.get_secret(config['db']['db_name_secret'])
        self.ip_type = (
            IPTypes.PRIVATE if os.environ.get("PRIVATE_IP") else IPTypes.PUBLIC
        )
        self._connector = None
        self._engine = None

    def getconn_string(self) -> pg8000.dbapi.Connection:
        """
        Get a connection to the PostgreSQL database.
        """
        return f"postgresql+pg8000://{self.db_user}:{self.db_pass}@/{self.db_name}?unix_sock=/cloudsql/{self.instance_connection_name}/.s.PGSQL.5432"

    # No interaction from the agent and the database is required at this time, commenting out the code below
    # @contextmanager
    # def get_engine(self):
    #     """
    #     Context manager that properly handles connector lifecycle.
    #     """
    #     connector = Connector(ip_type=self.ip_type, refresh_strategy="LAZY")
        
    #     def get_conn():
    #         return connector.connect(
    #             self.instance_connection_name,
    #             "pg8000",
    #             user=self.db_user,
    #             password=self.db_pass,
    #             db=self.db_name,
    #         )
        
    #     engine = sqlalchemy.create_engine(
    #         "postgresql+pg8000://",
    #         creator=get_conn,
    #         pool_size=5,
    #         max_overflow=2,
    #         pool_pre_ping=True,
    #         pool_recycle=300,
    #     )

    #     try:
    #         yield engine
    #     finally:
    #         # Properly close the engine and connector
    #         engine.dispose()
    #         connector.close()

