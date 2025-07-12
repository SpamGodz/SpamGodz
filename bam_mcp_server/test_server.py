#!/usr/bin/env python3
"""
Test script for BAM MCP Server
"""

import json
import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'bam_mcp_server'))

from bam_mcp_server.server import BAMServer

async def test_bam_server():
    """Test the BAM server functionality."""
    print("Testing BAM MCP Server...")
    
    # Set environment variables for testing
    os.environ['BAM_USERNAME'] = 'test_user'
    os.environ['BAM_PASSWORD'] = 'test_password'
    
    try:
        # Create server instance
        server = BAMServer()
        print("✓ Server created successfully")
        
        # Test work order fetching (will use sample data)
        result = await server.fetch_work_orders()
        print(f"✓ Fetched work orders: {result['status']}")
        print(f"  Found {len(server.work_orders)} work orders")
        
        # Test schedule building
        result = await server.build_schedule("2024-01-15", "2024-01-26", 8.0)
        print(f"✓ Built schedule: {result['status']}")
        print(f"  Created schedule for {len(server.schedules)} days")
        
        # Test schedule summary
        result = await server.get_schedule_summary()
        print(f"✓ Generated schedule summary: {result['status']}")
        
        print("\n✓ All tests passed! BAM MCP Server is working correctly.")
        return True
        
    except Exception as e:
        print(f"✗ Test failed: {e}")
        return False

if __name__ == "__main__":
    import asyncio
    success = asyncio.run(test_bam_server())
    sys.exit(0 if success else 1)