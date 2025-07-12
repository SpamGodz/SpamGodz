#!/usr/bin/env python3
"""
BAM MCP Server

A Model Context Protocol server for managing work orders and scheduling from BAM Barrister.
"""

import asyncio
import json
import logging
import os
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional, Sequence

from mcp.server import Server, InitializationOptions, NotificationOptions
from mcp.server.stdio import stdio_server
from mcp.types import (
    CallToolRequest,
    CallToolResult,
    EmbeddedResource,
    ImageContent,
    ListResourcesRequest,
    ListResourcesResult,
    ListToolsRequest,
    ListToolsResult,
    ReadResourceRequest,
    ReadResourceResult,
    Resource,
    ResourceContents,
    TextContent,
    Tool,
)
from pydantic import BaseModel, Field
from pydantic_settings import BaseSettings

from .models import WorkOrder, Schedule
from .web_scraper import BAMWebScraper
from .scheduler import WorkOrderScheduler

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class Settings(BaseSettings):
    """Configuration settings for the BAM MCP Server."""
    
    bam_username: str = Field(..., description="BAM Barrister username")
    bam_password: str = Field(..., description="BAM Barrister password")
    bam_url: str = Field(default="https://bam.barrister.com/technician", description="BAM Barrister URL")
    headless: bool = Field(default=True, description="Run browser in headless mode")
    
    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"





class BAMServer:
    """BAM MCP Server implementation."""
    
    def __init__(self):
        self.settings = Settings()
        self.web_scraper = BAMWebScraper(
            username=self.settings.bam_username,
            password=self.settings.bam_password,
            base_url=self.settings.bam_url,
            headless=self.settings.headless
        )
        self.scheduler = WorkOrderScheduler()
        self.work_orders: List[WorkOrder] = []
        self.schedules: List[Schedule] = []
        
    async def login_to_bam(self) -> Dict[str, Any]:
        """Login to BAM Barrister system."""
        try:
            success = await self.web_scraper.login()
            if success:
                logger.info("Successfully logged into BAM Barrister")
                return {"status": "success", "message": "Successfully logged into BAM Barrister"}
            else:
                logger.error("Failed to login to BAM Barrister")
                return {"status": "error", "message": "Failed to login to BAM Barrister"}
        except Exception as e:
            logger.error(f"Error logging into BAM: {e}")
            return {"status": "error", "message": f"Error logging into BAM: {str(e)}"}
    
    async def fetch_work_orders(self) -> Dict[str, Any]:
        """Fetch work orders from BAM Barrister."""
        try:
            raw_orders = await self.web_scraper.get_work_orders()
            self.work_orders = [
                WorkOrder(
                    id=order.get("id", ""),
                    title=order.get("title", ""),
                    description=order.get("description", ""),
                    priority=order.get("priority", "medium"),
                    status=order.get("status", "pending"),
                    assigned_to=order.get("assigned_to"),
                    due_date=datetime.fromisoformat(order["due_date"]) if order.get("due_date") else None,
                    created_date=datetime.fromisoformat(order["created_date"]) if order.get("created_date") else datetime.now(),
                    location=order.get("location"),
                    customer=order.get("customer"),
                    estimated_hours=order.get("estimated_hours")
                )
                for order in raw_orders
            ]
            
            logger.info(f"Fetched {len(self.work_orders)} work orders")
            return {
                "status": "success",
                "message": f"Successfully fetched {len(self.work_orders)} work orders",
                "work_orders": [order.model_dump() for order in self.work_orders]
            }
        except Exception as e:
            logger.error(f"Error fetching work orders: {e}")
            return {"status": "error", "message": f"Error fetching work orders: {str(e)}"}
    
    async def build_schedule(self, start_date: str, end_date: str, max_hours_per_day: float = 8.0) -> Dict[str, Any]:
        """Build a schedule for work orders."""
        try:
            start_dt = datetime.fromisoformat(start_date)
            end_dt = datetime.fromisoformat(end_date)
            
            self.schedules = await self.scheduler.create_schedule(
                work_orders=self.work_orders,
                start_date=start_dt,
                end_date=end_dt,
                max_hours_per_day=max_hours_per_day
            )
            
            logger.info(f"Built schedule with {len(self.schedules)} days")
            return {
                "status": "success",
                "message": f"Successfully built schedule for {len(self.schedules)} days",
                "schedule": [schedule.model_dump() for schedule in self.schedules]
            }
        except Exception as e:
            logger.error(f"Error building schedule: {e}")
            return {"status": "error", "message": f"Error building schedule: {str(e)}"}
    
    async def get_schedule_summary(self) -> Dict[str, Any]:
        """Get a summary of the current schedule."""
        try:
            if not self.schedules:
                return {"status": "error", "message": "No schedule available. Please build a schedule first."}
            
            total_work_orders = sum(len(schedule.work_orders) for schedule in self.schedules)
            total_hours = sum(schedule.total_hours for schedule in self.schedules)
            
            summary = {
                "total_days": len(self.schedules),
                "total_work_orders": total_work_orders,
                "total_hours": total_hours,
                "schedule_overview": [
                    {
                        "date": schedule.date.isoformat(),
                        "work_orders_count": len(schedule.work_orders),
                        "total_hours": schedule.total_hours,
                        "availability_hours": schedule.availability_hours
                    }
                    for schedule in self.schedules
                ]
            }
            
            return {
                "status": "success",
                "message": "Schedule summary retrieved successfully",
                "summary": summary
            }
        except Exception as e:
            logger.error(f"Error getting schedule summary: {e}")
            return {"status": "error", "message": f"Error getting schedule summary: {str(e)}"}


def create_server() -> Server:
    """Create and configure the MCP server."""
    server = Server("bam-mcp-server")
    bam_server = BAMServer()
    
    @server.list_tools()
    async def handle_list_tools() -> List[Tool]:
        """List available tools."""
        return [
            Tool(
                name="login_to_bam",
                description="Login to BAM Barrister system",
                inputSchema={
                    "type": "object",
                    "properties": {},
                    "required": []
                }
            ),
            Tool(
                name="fetch_work_orders",
                description="Fetch work orders from BAM Barrister",
                inputSchema={
                    "type": "object",
                    "properties": {},
                    "required": []
                }
            ),
            Tool(
                name="build_schedule",
                description="Build a schedule for work orders",
                inputSchema={
                    "type": "object",
                    "properties": {
                        "start_date": {
                            "type": "string",
                            "description": "Start date for the schedule (YYYY-MM-DD format)"
                        },
                        "end_date": {
                            "type": "string",
                            "description": "End date for the schedule (YYYY-MM-DD format)"
                        },
                        "max_hours_per_day": {
                            "type": "number",
                            "description": "Maximum hours per day (default: 8.0)",
                            "default": 8.0
                        }
                    },
                    "required": ["start_date", "end_date"]
                }
            ),
            Tool(
                name="get_schedule_summary",
                description="Get a summary of the current schedule",
                inputSchema={
                    "type": "object",
                    "properties": {},
                    "required": []
                }
            ),
            Tool(
                name="get_work_orders",
                description="Get the list of fetched work orders",
                inputSchema={
                    "type": "object",
                    "properties": {},
                    "required": []
                }
            ),
        ]
    
    @server.call_tool()
    async def handle_call_tool(name: str, arguments: Dict[str, Any]) -> List[TextContent]:
        """Handle tool calls."""
        try:
            if name == "login_to_bam":
                result = await bam_server.login_to_bam()
                return [TextContent(
                    type="text",
                    text=json.dumps(result, indent=2)
                )]
            
            elif name == "fetch_work_orders":
                result = await bam_server.fetch_work_orders()
                return [TextContent(
                    type="text",
                    text=json.dumps(result, indent=2)
                )]
            
            elif name == "build_schedule":
                start_date = arguments.get("start_date")
                end_date = arguments.get("end_date")
                max_hours_per_day = arguments.get("max_hours_per_day", 8.0)
                
                result = await bam_server.build_schedule(start_date, end_date, max_hours_per_day)
                return [TextContent(
                    type="text",
                    text=json.dumps(result, indent=2)
                )]
            
            elif name == "get_schedule_summary":
                result = await bam_server.get_schedule_summary()
                return [TextContent(
                    type="text",
                    text=json.dumps(result, indent=2)
                )]
            
            elif name == "get_work_orders":
                work_orders = [order.model_dump() for order in bam_server.work_orders]
                result = {
                    "status": "success",
                    "message": f"Retrieved {len(work_orders)} work orders",
                    "work_orders": work_orders
                }
                return [TextContent(
                    type="text",
                    text=json.dumps(result, indent=2)
                )]
            
            else:
                return [TextContent(
                    type="text",
                    text=f"Unknown tool: {name}"
                )]
        
        except Exception as e:
            logger.error(f"Error handling tool call {name}: {e}")
            return [TextContent(
                type="text",
                text=f"Error: {str(e)}"
            )]
    
    @server.list_resources()
    async def handle_list_resources() -> List[Resource]:
        """List available resources."""
        return [
            Resource(
                uri="bam://work-orders",
                name="Work Orders",
                description="List of work orders from BAM Barrister",
                mimeType="application/json"
            ),
            Resource(
                uri="bam://schedule",
                name="Schedule",
                description="Current work order schedule",
                mimeType="application/json"
            )
        ]
    
    @server.read_resource()
    async def handle_read_resource(uri: str) -> str:
        """Handle resource reads."""
        try:
            if uri == "bam://work-orders":
                work_orders = [order.model_dump() for order in bam_server.work_orders]
                return json.dumps(work_orders, indent=2, default=str)
            
            elif uri == "bam://schedule":
                schedules = [schedule.model_dump() for schedule in bam_server.schedules]
                return json.dumps(schedules, indent=2, default=str)
            
            else:
                raise ValueError(f"Unknown resource: {uri}")
        
        except Exception as e:
            logger.error(f"Error reading resource {uri}: {e}")
            raise
    
    return server


async def main():
    """Main entry point for the server."""
    server = create_server()
    
    # Run the server using stdio
    async with stdio_server(server) as (read_stream, write_stream):
        await server.run(
            read_stream,
            write_stream,
            InitializationOptions(
                server_name="bam-mcp-server",
                server_version="0.1.0",
                capabilities=server.get_capabilities(
                    notification_options=NotificationOptions(),
                    experimental_capabilities={}
                )
            )
        )


if __name__ == "__main__":
    asyncio.run(main())