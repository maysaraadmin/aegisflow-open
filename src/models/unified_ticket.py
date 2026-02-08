"""
Unified ticket model for cross-platform normalization
"""
from datetime import datetime
from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field
from enum import Enum


class TicketStatus(str, Enum):
    """Standardized ticket statuses"""
    OPEN = "open"
    IN_PROGRESS = "in_progress"
    PENDING = "pending"
    RESOLVED = "resolved"
    CLOSED = "closed"
    REOPENED = "reopened"


class TicketPriority(str, Enum):
    """Standardized priority levels"""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class UnifiedTicket(BaseModel):
    """Unified ticket model across all platforms"""
    
    # Core identifiers
    ticket_id: str = Field(..., description="Unique ticket identifier")
    source: str = Field(..., description="Source system (jira, zendesk, zoho)")
    source_id: str = Field(..., description="Original ID in source system")
    
    # Basic ticket information
    title: str = Field(..., description="Ticket title/subject")
    description: str = Field(..., description="Full ticket description")
    status: TicketStatus = Field(..., description="Current ticket status")
    priority: TicketPriority = Field(..., description="Ticket priority")
    
    # People
    assignee: Optional[str] = Field(None, description="Assigned user email/name")
    reporter: Optional[str] = Field(None, description="Reporter email/name")
    
    # Timestamps
    created_at: Optional[datetime] = Field(None, description="Creation timestamp")
    updated_at: Optional[datetime] = Field(None, description="Last update timestamp")
    resolved_at: Optional[datetime] = Field(None, description="Resolution timestamp")
    
    # AI-enriched fields
    tags: List[str] = Field(default_factory=list, description="AI-generated tags")
    summary: Optional[str] = Field(None, description="AI-generated summary")
    priority_score: float = Field(default=0.0, description="Calculated priority score")
    
    # Metadata
    metadata: Dict[str, Any] = Field(default_factory=dict, description="Additional source-specific data")
    
    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat() if v else None
        }
    
    @classmethod
    def from_jira(cls, jira_issue: Dict) -> "UnifiedTicket":
        """Create UnifiedTicket from Jira issue"""
        fields = jira_issue.get("fields", {})
        
        # Map priority
        priority_name = fields.get("priority", {}).get("name", "medium").lower()
        priority_map = {
            "lowest": TicketPriority.LOW,
            "low": TicketPriority.LOW,
            "medium": TicketPriority.MEDIUM,
            "high": TicketPriority.HIGH,
            "highest": TicketPriority.HIGH,
            "critical": TicketPriority.CRITICAL
        }
        priority = priority_map.get(priority_name, TicketPriority.MEDIUM)
        
        # Map status
        status_name = fields.get("status", {}).get("name", "open").lower()
        status_map = {
            "to do": TicketStatus.OPEN,
            "open": TicketStatus.OPEN,
            "in progress": TicketStatus.IN_PROGRESS,
            "review": TicketStatus.PENDING,
            "done": TicketStatus.RESOLVED,
            "resolved": TicketStatus.RESOLVED,
            "closed": TicketStatus.CLOSED,
            "reopened": TicketStatus.REOPENED
        }
        status = status_map.get(status_name, TicketStatus.OPEN)
        
        return cls(
            ticket_id=f"jira-{jira_issue['id']}",
            source="jira",
            source_id=jira_issue["id"],
            title=fields.get("summary", ""),
            description=fields.get("description", ""),
            status=status,
            priority=priority,
            assignee=fields.get("assignee", {}).get("displayName"),
            reporter=fields.get("reporter", {}).get("displayName"),
            created_at=datetime.fromisoformat(fields.get("created", "").replace("Z", "+00:00")) if fields.get("created") else None,
            updated_at=datetime.fromisoformat(fields.get("updated", "").replace("Z", "+00:00")) if fields.get("updated") else None,
            resolved_at=datetime.fromisoformat(fields.get("resolutiondate", "").replace("Z", "+00:00")) if fields.get("resolutiondate") else None,
            metadata={
                "issue_type": fields.get("issuetype", {}).get("name"),
                "labels": fields.get("labels", []),
                "components": [c.get("name") for c in fields.get("components", [])],
                "project": fields.get("project", {}).get("key"),
                "original_data": jira_issue
            }
        )
    
    @classmethod
    def from_zendesk(cls, zendesk_ticket: Dict) -> "UnifiedTicket":
        """Create UnifiedTicket from Zendesk ticket"""
        # Map priority
        priority_map = {
            "low": TicketPriority.LOW,
            "normal": TicketPriority.MEDIUM,
            "high": TicketPriority.HIGH,
            "urgent": TicketPriority.CRITICAL
        }
        priority = priority_map.get(zendesk_ticket.get("priority", "normal"), TicketPriority.MEDIUM)
        
        # Map status
        status_map = {
            "new": TicketStatus.OPEN,
            "open": TicketStatus.OPEN,
            "pending": TicketStatus.PENDING,
            "hold": TicketStatus.PENDING,
            "solved": TicketStatus.RESOLVED,
            "closed": TicketStatus.CLOSED
        }
        status = status_map.get(zendesk_ticket.get("status", "new"), TicketStatus.OPEN)
        
        return cls(
            ticket_id=f"zendesk-{zendesk_ticket['id']}",
            source="zendesk",
            source_id=str(zendesk_ticket["id"]),
            title=zendesk_ticket.get("subject", ""),
            description=zendesk_ticket.get("description", ""),
            status=status,
            priority=priority,
            assignee=zendesk_ticket.get("assignee_email"),
            reporter=zendesk_ticket.get("requester_email"),
            created_at=datetime.fromisoformat(zendesk_ticket.get("created_at", "").replace("Z", "+00:00")) if zendesk_ticket.get("created_at") else None,
            updated_at=datetime.fromisoformat(zendesk_ticket.get("updated_at", "").replace("Z", "+00:00")) if zendesk_ticket.get("updated_at") else None,
            resolved_at=datetime.fromisoformat(zendesk_ticket.get("solved_at", "").replace("Z", "+00:00")) if zendesk_ticket.get("solved_at") else None,
            metadata={
                "ticket_type": zendesk_ticket.get("type"),
                "tags": zendesk_ticket.get("tags", []),
                "via": zendesk_ticket.get("via", {}),
                "custom_fields": zendesk_ticket.get("custom_fields", []),
                "original_data": zendesk_ticket
            }
        )
    
    @classmethod
    def from_zoho(cls, zoho_ticket: Dict) -> "UnifiedTicket":
        """Create UnifiedTicket from Zoho ticket"""
        # Map priority
        priority_map = {
            "low": TicketPriority.LOW,
            "medium": TicketPriority.MEDIUM,
            "high": TicketPriority.HIGH,
            "urgent": TicketPriority.CRITICAL
        }
        priority = priority_map.get(zoho_ticket.get("Priority", "medium"), TicketPriority.MEDIUM)
        
        # Map status
        status_map = {
            "new": TicketStatus.OPEN,
            "open": TicketStatus.OPEN,
            "on hold": TicketStatus.PENDING,
            "escalated": TicketStatus.IN_PROGRESS,
            "closed": TicketStatus.CLOSED,
            "resolved": TicketStatus.RESOLVED
        }
        status = status_map.get(zoho_ticket.get("Status", "new"), TicketStatus.OPEN)
        
        return cls(
            ticket_id=f"zoho-{zoho_ticket.get('TicketID', '')}",
            source="zoho",
            source_id=str(zoho_ticket.get("TicketID", "")),
            title=zoho_ticket.get("Subject", ""),
            description=zoho_ticket.get("Description", ""),
            status=status,
            priority=priority,
            assignee=zoho_ticket.get("OwnerName"),
            reporter=zoho_ticket.get("ContactName"),
            created_at=datetime.fromisoformat(zoho_ticket.get("CreatedTime", "").replace("Z", "+00:00")) if zoho_ticket.get("CreatedTime") else None,
            updated_at=datetime.fromisoformat(zoho_ticket.get("ModifiedTime", "").replace("Z", "+00:00")) if zoho_ticket.get("ModifiedTime") else None,
            metadata={
                "category": zoho_ticket.get("Category"),
                "product": zoho_ticket.get("Product"),
                "module": zoho_ticket.get("Module"),
                "department": zoho_ticket.get("Department"),
                "original_data": zoho_ticket
            }
        )
