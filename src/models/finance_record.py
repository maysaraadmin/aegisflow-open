"""
Finance record model for financial data processing
"""
from datetime import datetime
from typing import Optional, Dict, Any
from pydantic import BaseModel, Field
from enum import Enum


class TransactionType(str, Enum):
    """Transaction types"""
    INCOME = "income"
    EXPENSE = "expense"
    TRANSFER = "transfer"


class FinanceRecord(BaseModel):
    """Unified finance record model"""
    
    # Core identifiers
    record_id: str = Field(..., description="Unique record identifier")
    source: str = Field(..., description="Source system")
    source_id: str = Field(..., description="Original ID in source system")
    
    # Transaction details
    transaction_type: TransactionType = Field(..., description="Type of transaction")
    amount: float = Field(..., description="Transaction amount")
    currency: str = Field(default="USD", description="Currency code")
    description: str = Field(..., description="Transaction description")
    
    # Dates
    transaction_date: datetime = Field(..., description="Date of transaction")
    created_at: Optional[datetime] = Field(None, description="Record creation date")
    
    # Categories
    category: Optional[str] = Field(None, description="Transaction category")
    subcategory: Optional[str] = Field(None, description="Transaction subcategory")
    
    # Accounts
    account: Optional[str] = Field(None, description="Account name")
    counterparty: Optional[str] = Field(None, description="Other party in transaction")
    
    # Metadata
    metadata: Dict[str, Any] = Field(default_factory=dict, description="Additional data")
    
    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat() if v else None
        }
