"""
Base connector class for all external integrations
"""
from abc import ABC, abstractmethod
from typing import List, Dict, Any, Optional
from datetime import datetime
import logging
from tenacity import retry, stop_after_attempt, wait_exponential


class BaseConnector(ABC):
    """Base class for all connectors"""
    
    def __init__(self, name: str):
        self.name = name
        self.logger = logging.getLogger(f"connector.{name}")
    
    @abstractmethod
    async def authenticate(self) -> bool:
        """Authenticate with the service"""
        pass
    
    @abstractmethod
    async def test_connection(self) -> bool:
        """Test connection to the service"""
        pass
    
    @abstractmethod
    async def get_tickets_since(self, since_date: datetime) -> List[Dict]:
        """Get tickets updated since a specific date"""
        pass
    
    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=4, max=10))
    async def _make_request(self, method: str, url: str, **kwargs) -> Dict:
        """Make HTTP request with retry logic"""
        # This should be implemented by subclasses
        pass
    
    def _handle_error(self, error: Exception, context: str) -> None:
        """Handle and log errors"""
        self.logger.error(f"Error in {context}: {str(error)}")
        raise error
