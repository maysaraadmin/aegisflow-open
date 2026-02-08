"""
Jira connector for ticket extraction and management
"""
from typing import List, Dict, Any, Optional
from datetime import datetime
import requests
from atlassian import Jira
import logging

from .base_connector import BaseConnector
from ..config.settings import settings


class JiraClient(BaseConnector):
    """Jira API client"""
    
    def __init__(self):
        super().__init__("jira")
        self.client = None
        self.base_url = settings.JIRA_URL
        self.username = settings.JIRA_USERNAME
        self.api_token = settings.JIRA_API_TOKEN
    
    async def authenticate(self) -> bool:
        """Authenticate with Jira"""
        try:
            if not all([self.base_url, self.username, self.api_token]):
                raise ValueError("Missing Jira configuration")
            
            self.client = Jira(
                url=self.base_url,
                username=self.username,
                password=self.api_token,
                cloud=True
            )
            
            # Test authentication
            user = self.client.current_user()
            self.logger.info(f"Authenticated as Jira user: {user.get('displayName')}")
            return True
            
        except Exception as e:
            self._handle_error(e, "Jira authentication")
            return False
    
    async def test_connection(self) -> bool:
        """Test Jira connection"""
        try:
            if not self.client:
                await self.authenticate()
            
            self.client.server_info()
            self.logger.info("Jira connection test successful")
            return True
            
        except Exception as e:
            self._handle_error(e, "Jira connection test")
            return False
    
    async def get_tickets_since(self, since_date: datetime) -> List[Dict]:
        """Get Jira issues updated since date"""
        try:
            if not self.client:
                await self.authenticate()
            
            # Format date for JQL
            since_str = since_date.strftime("%Y-%m-%d %H:%M")
            
            # JQL query to get issues updated since date
            jql = f"updated >= '{since_str}' ORDER BY updated DESC"
            
            # Get issues
            issues = self.client.jql(jql, limit=1000)
            
            if not issues or "issues" not in issues:
                self.logger.warning(f"No issues found since {since_date}")
                return []
            
            self.logger.info(f"Found {len(issues['issues'])} Jira issues since {since_date}")
            return issues["issues"]
            
        except Exception as e:
            self._handle_error(e, "Jira ticket extraction")
            return []
    
    async def get_issue_details(self, issue_id: str) -> Optional[Dict]:
        """Get detailed information for a specific issue"""
        try:
            if not self.client:
                await self.authenticate()
            
            issue = self.client.issue(issue_id, expand="changelog,comments")
            return issue
            
        except Exception as e:
            self._handle_error(e, f"Jira issue details for {issue_id}")
            return None
    
    async def update_issue(self, issue_id: str, fields: Dict[str, Any]) -> bool:
        """Update issue fields"""
        try:
            if not self.client:
                await self.authenticate()
            
            self.client.update_issue(issue_id, fields)
            self.logger.info(f"Updated Jira issue {issue_id}")
            return True
            
        except Exception as e:
            self._handle_error(e, f"Jira issue update for {issue_id}")
            return False
    
    async def add_comment(self, issue_id: str, comment: str) -> bool:
        """Add comment to issue"""
        try:
            if not self.client:
                await self.authenticate()
            
            self.client.add_comment(issue_id, comment)
            self.logger.info(f"Added comment to Jira issue {issue_id}")
            return True
            
        except Exception as e:
            self._handle_error(e, f"Jira comment for {issue_id}")
            return False
    
    async def get_projects(self) -> List[Dict]:
        """Get all accessible projects"""
        try:
            if not self.client:
                await self.authenticate()
            
            projects = self.client.projects()
            return projects
            
        except Exception as e:
            self._handle_error(e, "Jira projects fetch")
            return []
    
    async def search_issues(self, jql: str, limit: int = 100) -> List[Dict]:
        """Search issues using JQL"""
        try:
            if not self.client:
                await self.authenticate()
            
            result = self.client.jql(jql, limit=limit)
            return result.get("issues", [])
            
        except Exception as e:
            self._handle_error(e, f"Jira search with JQL: {jql}")
            return []
