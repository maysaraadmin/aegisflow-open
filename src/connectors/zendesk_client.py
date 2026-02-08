"""
Zendesk connector for ticket extraction and management
"""
from typing import List, Dict, Any, Optional
from datetime import datetime
import zenpy
from zenpy import Zenpy
import logging

from .base_connector import BaseConnector
from ..config.settings import settings


class ZendeskClient(BaseConnector):
    """Zendesk API client"""
    
    def __init__(self):
        super().__init__("zendesk")
        self.client = None
        self.subdomain = settings.ZENDESK_SUBDOMAIN
        self.email = settings.ZENDESK_EMAIL
        self.api_token = settings.ZENDESK_API_TOKEN
    
    async def authenticate(self) -> bool:
        """Authenticate with Zendesk"""
        try:
            if not all([self.subdomain, self.email, self.api_token]):
                raise ValueError("Missing Zendesk configuration")
            
            self.client = Zenpy(
                subdomain=self.subdomain,
                email=self.email,
                token=self.api_token
            )
            
            # Test authentication
            user = self.client.users.me()
            self.logger.info(f"Authenticated as Zendesk user: {user.name}")
            return True
            
        except Exception as e:
            self._handle_error(e, "Zendesk authentication")
            return False
    
    async def test_connection(self) -> bool:
        """Test Zendesk connection"""
        try:
            if not self.client:
                await self.authenticate()
            
            # Try to get current user
            self.client.users.me()
            self.logger.info("Zendesk connection test successful")
            return True
            
        except Exception as e:
            self._handle_error(e, "Zendesk connection test")
            return False
    
    async def get_tickets_since(self, since_date: datetime) -> List[Dict]:
        """Get Zendesk tickets updated since date"""
        try:
            if not self.client:
                await self.authenticate()
            
            # Format date for Zendesk API
            since_str = since_date.strftime("%Y-%m-%dT%H:%M:%SZ")
            
            # Search for tickets updated since date
            tickets = list(self.client.search(
                f"type:ticket updated>{since_str}",
                sort_order="desc",
                sort_by="updated_at"
            ))
            
            # Convert to dict format
            ticket_dicts = []
            for ticket in tickets:
                ticket_dict = {
                    "id": ticket.id,
                    "subject": ticket.subject,
                    "description": ticket.description,
                    "status": ticket.status,
                    "priority": ticket.priority,
                    "type": ticket.type,
                    "created_at": ticket.created_at,
                    "updated_at": ticket.updated_at,
                    "solved_at": ticket.solved_at,
                    "requester_email": ticket.requester.email if ticket.requester else None,
                    "assignee_email": ticket.assignee.email if ticket.assignee else None,
                    "tags": ticket.tags,
                    "via": ticket.via,
                    "custom_fields": [
                        {
                            "id": cf.id,
                            "value": cf.value
                        } for cf in ticket.custom_fields
                    ]
                }
                ticket_dicts.append(ticket_dict)
            
            self.logger.info(f"Found {len(ticket_dicts)} Zendesk tickets since {since_date}")
            return ticket_dicts
            
        except Exception as e:
            self._handle_error(e, "Zendesk ticket extraction")
            return []
    
    async def get_ticket_details(self, ticket_id: int) -> Optional[Dict]:
        """Get detailed information for a specific ticket"""
        try:
            if not self.client:
                await self.authenticate()
            
            ticket = self.client.tickets(id=ticket_id)
            if not ticket:
                return None
            
            # Get comments
            comments = list(self.client.tickets.comments(ticket))
            
            ticket_dict = {
                "id": ticket.id,
                "subject": ticket.subject,
                "description": ticket.description,
                "status": ticket.status,
                "priority": ticket.priority,
                "type": ticket.type,
                "created_at": ticket.created_at,
                "updated_at": ticket.updated_at,
                "solved_at": ticket.solved_at,
                "requester_email": ticket.requester.email if ticket.requester else None,
                "assignee_email": ticket.assignee.email if ticket.assignee else None,
                "tags": ticket.tags,
                "via": ticket.via,
                "custom_fields": [
                    {
                        "id": cf.id,
                        "value": cf.value
                    } for cf in ticket.custom_fields
                ],
                "comments": [
                    {
                        "id": comment.id,
                        "body": comment.body,
                        "created_at": comment.created_at,
                        "author_email": comment.author.email if comment.author else None
                    } for comment in comments
                ]
            }
            
            return ticket_dict
            
        except Exception as e:
            self._handle_error(e, f"Zendesk ticket details for {ticket_id}")
            return None
    
    async def update_ticket(self, ticket_id: int, fields: Dict[str, Any]) -> bool:
        """Update ticket fields"""
        try:
            if not self.client:
                await self.authenticate()
            
            ticket = self.client.tickets(id=ticket_id)
            if not ticket:
                return False
            
            # Update fields
            for field, value in fields.items():
                if hasattr(ticket, field):
                    setattr(ticket, field, value)
            
            self.client.tickets.update(ticket)
            self.logger.info(f"Updated Zendesk ticket {ticket_id}")
            return True
            
        except Exception as e:
            self._handle_error(e, f"Zendesk ticket update for {ticket_id}")
            return False
    
    async def add_comment(self, ticket_id: int, comment: str, is_public: bool = True) -> bool:
        """Add comment to ticket"""
        try:
            if not self.client:
                await self.authenticate()
            
            self.client.tickets.add_comment(
                ticket=ticket_id,
                comment=comment,
                is_public=is_public
            )
            self.logger.info(f"Added comment to Zendesk ticket {ticket_id}")
            return True
            
        except Exception as e:
            self._handle_error(e, f"Zendesk comment for {ticket_id}")
            return False
    
    async def search_tickets(self, query: str, limit: int = 100) -> List[Dict]:
        """Search tickets using Zendesk query syntax"""
        try:
            if not self.client:
                await self.authenticate()
            
            tickets = list(self.client.search(query, sort_order="desc", limit=limit))
            
            ticket_dicts = []
            for ticket in tickets:
                ticket_dict = {
                    "id": ticket.id,
                    "subject": ticket.subject,
                    "status": ticket.status,
                    "priority": ticket.priority,
                    "created_at": ticket.created_at,
                    "updated_at": ticket.updated_at
                }
                ticket_dicts.append(ticket_dict)
            
            return ticket_dicts
            
        except Exception as e:
            self._handle_error(e, f"Zendesk search: {query}")
            return []
