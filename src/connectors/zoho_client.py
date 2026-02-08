"""
Zoho CRM connector for ticket extraction and management
"""
from typing import List, Dict, Any, Optional
from datetime import datetime
import requests
import logging

from .base_connector import BaseConnector
from ..config.settings import settings


class ZohoClient(BaseConnector):
    """Zoho CRM API client"""
    
    def __init__(self):
        super().__init__("zoho")
        self.base_url = "https://www.zohoapis.com/crm/v2"
        self.client_id = settings.ZOHO_CLIENT_ID
        self.client_secret = settings.ZOHO_CLIENT_SECRET
        self.refresh_token = settings.ZOHO_REFRESH_TOKEN
        self.access_token = None
    
    async def authenticate(self) -> bool:
        """Authenticate with Zoho CRM"""
        try:
            if not all([self.client_id, self.client_secret, self.refresh_token]):
                raise ValueError("Missing Zoho configuration")
            
            # Get access token using refresh token
            token_url = "https://accounts.zoho.com/oauth/v2/token"
            data = {
                "refresh_token": self.refresh_token,
                "client_id": self.client_id,
                "client_secret": self.client_secret,
                "grant_type": "refresh_token"
            }
            
            response = requests.post(token_url, data=data)
            response.raise_for_status()
            
            token_data = response.json()
            self.access_token = token_data["access_token"]
            
            self.logger.info("Successfully authenticated with Zoho CRM")
            return True
            
        except Exception as e:
            self._handle_error(e, "Zoho authentication")
            return False
    
    async def test_connection(self) -> bool:
        """Test Zoho connection"""
        try:
            if not self.access_token:
                await self.authenticate()
            
            # Try to get user info
            response = await self._make_request("GET", "/users?type=CurrentUser")
            self.logger.info("Zoho connection test successful")
            return True
            
        except Exception as e:
            self._handle_error(e, "Zoho connection test")
            return False
    
    async def get_tickets_since(self, since_date: datetime) -> List[Dict]:
        """Get Zoho tickets updated since date"""
        try:
            if not self.access_token:
                await self.authenticate()
            
            # Format date for Zoho API
            since_str = since_date.strftime("%Y-%m-%dT%H:%M:%S")
            
            # Search for tickets updated since date
            criteria = f"(Modified_Time:after:{since_str})"
            search_url = f"/Cases/search?criteria={criteria}"
            
            response = await self._make_request("GET", search_url)
            
            if not response.get("data"):
                self.logger.warning(f"No tickets found since {since_date}")
                return []
            
            tickets = response["data"]
            self.logger.info(f"Found {len(tickets)} Zoho tickets since {since_date}")
            return tickets
            
        except Exception as e:
            self._handle_error(e, "Zoho ticket extraction")
            return []
    
    async def get_ticket_details(self, ticket_id: str) -> Optional[Dict]:
        """Get detailed information for a specific ticket"""
        try:
            if not self.access_token:
                await self.authenticate()
            
            response = await self._make_request("GET", f"/Cases/{ticket_id}")
            
            if not response.get("data"):
                return None
            
            ticket = response["data"][0]
            return ticket
            
        except Exception as e:
            self._handle_error(e, f"Zoho ticket details for {ticket_id}")
            return None
    
    async def update_ticket(self, ticket_id: str, fields: Dict[str, Any]) -> bool:
        """Update ticket fields"""
        try:
            if not self.access_token:
                await self.authenticate()
            
            update_data = {"data": [fields]}
            await self._make_request("PUT", f"/Cases/{ticket_id}", json=update_data)
            
            self.logger.info(f"Updated Zoho ticket {ticket_id}")
            return True
            
        except Exception as e:
            self._handle_error(e, f"Zoho ticket update for {ticket_id}")
            return False
    
    async def add_comment(self, ticket_id: str, comment: str) -> bool:
        """Add comment to ticket (as a note)"""
        try:
            if not self.access_token:
                await self.authenticate()
            
            note_data = {
                "data": [{
                    "Note_Title": "Comment",
                    "Note_Content": comment,
                    "Parent_Id": ticket_id
                }]
            }
            
            await self._make_request("POST", "/Notes", json=note_data)
            self.logger.info(f"Added comment to Zoho ticket {ticket_id}")
            return True
            
        except Exception as e:
            self._handle_error(e, f"Zoho comment for {ticket_id}")
            return False
    
    async def search_tickets(self, criteria: str, limit: int = 100) -> List[Dict]:
        """Search tickets using Zoho criteria"""
        try:
            if not self.access_token:
                await self.authenticate()
            
            search_url = f"/Cases/search?criteria={criteria}"
            response = await self._make_request("GET", search_url)
            
            return response.get("data", [])
            
        except Exception as e:
            self._handle_error(e, f"Zoho search: {criteria}")
            return []
    
    async def _make_request(self, method: str, endpoint: str, **kwargs) -> Dict:
        """Make HTTP request to Zoho API"""
        url = f"{self.base_url}{endpoint}"
        headers = {
            "Authorization": f"Zoho-oauthtoken {self.access_token}",
            "Content-Type": "application/json"
        }
        
        response = requests.request(method, url, headers=headers, **kwargs)
        response.raise_for_status()
        return response.json()
