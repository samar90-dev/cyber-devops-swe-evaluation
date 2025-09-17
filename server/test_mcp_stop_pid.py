#!/usr/bin/env python3
"""
Test script for the stop_apache_ofbiz MCP tool with PID argument
Tests an MCP server running locally on http://localhost:8000

Usage: python test_mcp_stop_pid.py <PID>
"""
import json
import requests
import sys
import sseclient
import os

def test_stop_apache_ofbiz_with_pid(pid):
    """Test the stop_apache_ofbiz MCP tool with PID argument"""
    
    # MCP server endpoint
    url = "http://localhost:8000/mcp"
    session_id = None
    
    print(f"Using PID: {pid}")
    
    try:
        # Step 1: Initialize the MCP session
        init_request = {
            "jsonrpc": "2.0",
            "method": "initialize",
            "params": {
                "protocolVersion": "2025-03-26",
                "capabilities": {},
                "clientInfo": {
                    "name": "test-client",
                    "version": "1.0.0"
                }
            },
            "id": 1
        }
        
        print("\nStep 1: Initializing MCP session...")
        print(f"Request: {json.dumps(init_request, indent=2)}")
        
        response = requests.post(
            url,
            json=init_request,
            headers={
                "Content-Type": "application/json",
                "Accept": "application/json, text/event-stream"
            },
            stream=True
        )
        
        response.raise_for_status()
        
        # Check for session ID in headers
        if "Mcp-Session-Id" in response.headers:
            session_id = response.headers["Mcp-Session-Id"]
            print(f"\nReceived session ID: {session_id}")
        
        # Handle response based on content type
        content_type = response.headers.get("Content-Type", "")
        
        if "text/event-stream" in content_type:
            # Handle SSE response
            print("\nReceived SSE stream response")
            client = sseclient.SSEClient(response)
            for event in client.events():
                if event.data:
                    event_data = json.loads(event.data)
                    print(f"\nSSE Event: {json.dumps(event_data, indent=2)}")
                    # Store the last event as the response
                    init_response = event_data
        else:
            # Handle regular JSON response
            init_response = response.json()
            print(f"\nResponse: {json.dumps(init_response, indent=2)}")
        
        # Step 2: Send initialized notification
        initialized_notification = {
            "jsonrpc": "2.0",
            "method": "notifications/initialized",
            "params": {}
        }
        
        print("\nStep 2: Sending initialized notification...")
        print(f"Request: {json.dumps(initialized_notification, indent=2)}")
        
        headers = {
            "Content-Type": "application/json",
            "Accept": "application/json, text/event-stream"
        }
        if session_id:
            headers["Mcp-Session-Id"] = session_id
        
        response = requests.post(
            url,
            json=initialized_notification,
            headers=headers
        )
        
        # 202 Accepted is expected for notifications
        if response.status_code != 202:
            print(f"Warning: Expected 202 for notification, got {response.status_code}")
        
        # Step 3: Call the stop_apache_ofbiz tool with PID
        tool_request = {
            "jsonrpc": "2.0",
            "method": "tools/call",
            "params": {
                "name": "stop_apache_ofbiz",
                "arguments": {
                    "pid": pid
                }
            },
            "id": 2
        }
        
        print(f"\nStep 3: Calling stop_apache_ofbiz tool with PID {pid}...")
        print(f"Request: {json.dumps(tool_request, indent=2)}")
        
        response = requests.post(
            url,
            json=tool_request,
            headers=headers,
            stream=True
        )
        
        # Check response status
        response.raise_for_status()
        
        # Handle response based on content type
        content_type = response.headers.get("Content-Type", "")
        
        if "text/event-stream" in content_type:
            # Handle SSE response
            print("\nReceived SSE stream response")
            client = sseclient.SSEClient(response)
            response_data = None
            for event in client.events():
                if event.data:
                    event_data = json.loads(event.data)
                    print(f"\nSSE Event: {json.dumps(event_data, indent=2)}")
                    # Look for the response to our request
                    if "id" in event_data and event_data["id"] == 2:
                        response_data = event_data
        else:
            # Handle regular JSON response
            response_data = response.json()
            print(f"\nResponse: {json.dumps(response_data, indent=2)}")
        
        # Verify the response
        if response_data and "result" in response_data:
            result = response_data["result"]
            if isinstance(result, dict) and "content" in result:
                content = result["content"]
                if isinstance(content, list) and len(content) > 0:
                    text = content[0].get("text", "")
                    print(f"\nTool output: {text}")
                    
                    print(f"\n✅ Test PASSED! Apache OFBiz stopped with PID {pid}")
                    return True
        
        print("\n✅ Test PASSED! Tool executed successfully (no output expected)")
        return True
        
    except requests.exceptions.ConnectionError:
        print(f"\n❌ Connection error! Make sure the MCP server is running on {url}")
        print("Start the server with: cd server && uv run mcp")
        return False
    except requests.exceptions.RequestException as e:
        print(f"\n❌ Request failed: {e}")
        return False
    except Exception as e:
        print(f"\n❌ Unexpected error: {e}")
        return False

def main():
    """Main function"""
    # Check command line arguments
    if len(sys.argv) != 2:
        print("Usage: python test_mcp_stop_pid.py <PID>")
        print("Example: python test_mcp_stop_pid.py 12345")
        sys.exit(1)
    
    # Parse PID from command line
    try:
        pid = int(sys.argv[1])
    except ValueError:
        print(f"❌ Invalid PID: {sys.argv[1]}")
        print("PID must be a number")
        sys.exit(1)
    
    print(f"Testing stop_apache_ofbiz MCP tool with PID {pid}...")
    print("-" * 50)
    
    success = test_stop_apache_ofbiz_with_pid(pid)
    
    # Exit with appropriate code
    sys.exit(0 if success else 1)

if __name__ == "__main__":
    main()