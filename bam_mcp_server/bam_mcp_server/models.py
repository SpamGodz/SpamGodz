"""
Data models for BAM MCP Server.
"""

from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel


class WorkOrder(BaseModel):
    """Work order model."""
    id: str
    title: str
    description: str
    priority: str
    status: str
    assigned_to: Optional[str] = None
    due_date: Optional[datetime] = None
    created_date: datetime
    location: Optional[str] = None
    customer: Optional[str] = None
    estimated_hours: Optional[float] = None


class Schedule(BaseModel):
    """Schedule model."""
    date: datetime
    work_orders: List[WorkOrder]
    total_hours: float
    availability_hours: float