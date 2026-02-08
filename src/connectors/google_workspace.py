"""
Google Workspace connector for Sheets and Drive integration
"""
from typing import List, Dict, Any, Optional
from datetime import datetime
import os
from googleapiclient.discovery import build
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from google.auth.transport.requests import Request
import logging

from .base_connector import BaseConnector
from ..config.settings import settings


class GoogleWorkspaceClient(BaseConnector):
    """Google Workspace API client"""
    
    def __init__(self):
        super().__init__("google_workspace")
        self.credentials_file = settings.GOOGLE_CREDENTIALS_FILE
        self.spreadsheet_id = settings.GOOGLE_SPREADSHEET_ID
        self.creds = None
        self.sheets_service = None
        self.drive_service = None
    
    async def authenticate(self) -> bool:
        """Authenticate with Google Workspace"""
        try:
            if not self.credentials_file:
                raise ValueError("Missing Google credentials file")
            
            # Define scopes
            SCOPES = [
                'https://www.googleapis.com/auth/spreadsheets.readonly',
                'https://www.googleapis.com/auth/drive.readonly'
            ]
            
            # Load credentials
            if os.path.exists('token.json'):
                self.creds = Credentials.from_authorized_user_file('token.json', SCOPES)
            
            # If there are no (valid) credentials available, let the user log in.
            if not self.creds or not self.creds.valid:
                if self.creds and self.creds.expired and self.creds.refresh_token:
                    self.creds.refresh(Request())
                else:
                    flow = InstalledAppFlow.from_client_secrets_file(self.credentials_file, SCOPES)
                    self.creds = flow.run_local_server(port=0)
                
                # Save the credentials for the next run
                with open('token.json', 'w') as token:
                    token.write(self.creds.to_json())
            
            # Build services
            self.sheets_service = build('sheets', 'v4', credentials=self.creds)
            self.drive_service = build('drive', 'v3', credentials=self.creds)
            
            self.logger.info("Successfully authenticated with Google Workspace")
            return True
            
        except Exception as e:
            self._handle_error(e, "Google Workspace authentication")
            return False
    
    async def test_connection(self) -> bool:
        """Test Google Workspace connection"""
        try:
            if not self.sheets_service:
                await self.authenticate()
            
            # Try to get spreadsheet metadata
            if self.spreadsheet_id:
                spreadsheet = self.sheets_service.spreadsheets().get(
                    spreadsheetId=self.spreadsheet_id
                ).execute()
                self.logger.info("Google Workspace connection test successful")
                return True
            else:
                self.logger.warning("No spreadsheet ID configured")
                return False
                
        except Exception as e:
            self._handle_error(e, "Google Workspace connection test")
            return False
    
    async def get_sheet_data(self, sheet_name: str = None, range_name: str = None) -> List[List[str]]:
        """Get data from Google Sheet"""
        try:
            if not self.sheets_service:
                await self.authenticate()
            
            if not self.spreadsheet_id:
                raise ValueError("No spreadsheet ID configured")
            
            # Default to first sheet if not specified
            if not range_name:
                if sheet_name:
                    range_name = f"'{sheet_name}'!A:Z"
                else:
                    range_name = "A:Z"
            
            result = self.sheets_service.spreadsheets().values().get(
                spreadsheetId=self.spreadsheet_id,
                range=range_name
            ).execute()
            
            values = result.get('values', [])
            self.logger.info(f"Retrieved {len(values)} rows from Google Sheet")
            return values
            
        except Exception as e:
            self._handle_error(e, "Google Sheets data retrieval")
            return []
    
    async def get_sheet_data_as_dicts(self, sheet_name: str = None, range_name: str = None) -> List[Dict]:
        """Get sheet data as list of dictionaries"""
        try:
            rows = await self.get_sheet_data(sheet_name, range_name)
            
            if not rows:
                return []
            
            # First row as headers
            headers = rows[0]
            data = []
            
            for row in rows[1:]:
                # Pad row to match headers length
                padded_row = row + [''] * (len(headers) - len(row))
                
                # Create dict
                row_dict = dict(zip(headers, padded_row))
                data.append(row_dict)
            
            return data
            
        except Exception as e:
            self._handle_error(e, "Google Sheets data conversion")
            return []
    
    async def write_to_sheet(self, data: List[List[str]], sheet_name: str = None, range_name: str = None) -> bool:
        """Write data to Google Sheet (requires additional scopes)"""
        try:
            if not self.sheets_service:
                await self.authenticate()
            
            if not self.spreadsheet_id:
                raise ValueError("No spreadsheet ID configured")
            
            if not range_name:
                if sheet_name:
                    range_name = f"'{sheet_name}'!A1"
                else:
                    range_name = "A1"
            
            body = {
                'values': data
            }
            
            result = self.sheets_service.spreadsheets().values().update(
                spreadsheetId=self.spreadsheet_id,
                range=range_name,
                valueInputOption="USER_ENTERED",
                body=body
            ).execute()
            
            self.logger.info(f"Updated {result.get('updatedCells')} cells in Google Sheet")
            return True
            
        except Exception as e:
            self._handle_error(e, "Google Sheets data write")
            return False
    
    async def list_spreadsheets(self) -> List[Dict]:
        """List available spreadsheets"""
        try:
            if not self.drive_service:
                await self.authenticate()
            
            # Search for spreadsheet files
            results = self.drive_service.files().list(
                q="mimeType='application/vnd.google-apps.spreadsheet'",
                pageSize=10,
                fields="nextPageToken, files(id, name, createdTime, modifiedTime)"
            ).execute()
            
            files = results.get('files', [])
            self.logger.info(f"Found {len(files)} spreadsheets")
            return files
            
        except Exception as e:
            self._handle_error(e, "Google Drive spreadsheets list")
            return []
    
    async def create_spreadsheet(self, title: str) -> Optional[str]:
        """Create a new spreadsheet"""
        try:
            if not self.sheets_service:
                await self.authenticate()
            
            spreadsheet_body = {
                'properties': {
                    'title': title
                }
            }
            
            spreadsheet = self.sheets_service.spreadsheets().create(
                body=spreadsheet_body,
                fields='spreadsheetId'
            ).execute()
            
            spreadsheet_id = spreadsheet.get('spreadsheetId')
            self.logger.info(f"Created spreadsheet with ID: {spreadsheet_id}")
            return spreadsheet_id
            
        except Exception as e:
            self._handle_error(e, "Google Sheets creation")
            return None
