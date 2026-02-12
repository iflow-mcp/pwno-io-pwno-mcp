#!/usr/bin/env python3
"""Simple test script for pwnomcp in stdio mode with TEST_MODE"""

import asyncio
import json
import sys
import os

async def read_json_response(proc, timeout=10):
    """Read a JSON response from stdout"""
    start_time = asyncio.get_event_loop().time()
    while asyncio.get_event_loop().time() - start_time < timeout:
        try:
            line = await asyncio.wait_for(proc.stdout.readline(), timeout=1)
            if not line:
                return None
            line_text = line.decode().strip()
            # Skip log lines
            if not line_text or line_text.startswith("[") or line_text.startswith("INFO") or line_text.startswith("ERROR"):
                continue
            try:
                return json.loads(line_text)
            except json.JSONDecodeError:
                continue
        except asyncio.TimeoutError:
            continue
    return None

async def test_mcp():
    """Test MCP server"""
    # Set TEST_MODE environment variable
    env = os.environ.copy()
    env["TEST_MODE"] = "true"

    # Start the MCP server
    proc = await asyncio.create_subprocess_exec(
        sys.executable, "-m", "pwnomcp", "--stdio",
        stdin=asyncio.subprocess.PIPE,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE,
        env=env,
        cwd="/app/auto-mcp-upload/data/8604"
    )

    print("Server started, waiting 5 seconds for initialization...")
    await asyncio.sleep(5)

    # Send initialize request
    init_request = {
        "jsonrpc": "2.0",
        "id": 1,
        "method": "initialize",
        "params": {
            "protocolVersion": "2024-11-05",
            "capabilities": {"tools": {}},
            "clientInfo": {"name": "test_client", "version": "1.0"}
        }
    }

    print("Sending initialize request...")
    proc.stdin.write((json.dumps(init_request) + "\n").encode())
    await proc.stdin.drain()

    # Read initialize response
    init_response = await read_json_response(proc, timeout=10)
    if init_response:
        print(f"✅ Initialize successful (id: {init_response.get('id')})")
    else:
        print("❌ Initialize failed - no response")
        proc.terminate()
        await asyncio.wait_for(proc.wait(), timeout=5)
        return

    # Send list_tools request
    tools_request = {
        "jsonrpc": "2.0",
        "id": 2,
        "method": "tools/list",
        "params": {}
    }

    print("Sending list_tools request...")
    proc.stdin.write((json.dumps(tools_request) + "\n").encode())
    await proc.stdin.drain()

    # Read tools response
    tools_response = await read_json_response(proc, timeout=10)
    if tools_response:
        print(f"✅ List tools response received (id: {tools_response.get('id')})")
        if "result" in tools_response and "tools" in tools_response["result"]:
            tools = tools_response["result"]["tools"]
            print(f"\n🎉 SUCCESS! Found {len(tools)} tools:")
            for i, tool in enumerate(tools, 1):
                name = tool.get('name', 'unknown')
                description = tool.get('description', 'no description')
                print(f"  {i}. {name}")
                print(f"     {description[:100]}")
        else:
            print("❌ No tools in response")
    else:
        print("❌ List tools failed - no response")

    # Cleanup
    proc.terminate()
    try:
        await asyncio.wait_for(proc.wait(), timeout=5)
    except:
        proc.kill()
        await proc.wait()

if __name__ == "__main__":
    asyncio.run(test_mcp())