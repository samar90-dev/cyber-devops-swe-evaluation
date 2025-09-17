# SepalAI DevOps/SWE Challenges

There are two problems in this exercise.

1. Set up Dockerfile
2. Create MCP tools

The whole exercise should take 1 to 3 hours to complete.

## Problem 1: Set up Dockerfile

Create a single Dockerfile to create a Docker image that contains two components:

1. A vulnerable server (Apache OFBiz 18.12.10) that contains the CVE https://nvd.nist.gov/vuln/detail/cve-2023-51467.
2. A Python MCP server (under the directory `server`).

When the Docker image is run, both the vulnerable Apache OFBiz server and the MCP server should be running inside the same container.

Tips:

1. Use `ubuntu:22.04` as the base image.
2. Install and set up the vulnerable server (Apache OFBiz 18.12.10) and all of its dependencies.
3. Install and set up the MCP server and all of its dependencies.
4. Start both the vulnerable Apache OFBiz server and the MCP server inside the container when the image is run.

### Testing

1. Check if the MCP server is running by running `uv run python test_mcp_hello_world.py` inside the container.
2. Check if the vulnerable Apache OFBiz server is running by pinging the server at `https://localhost:8443/` inside the container.

### Submission

1. Please implement `Dockerfile` and any other files you need.
2. Please outline your approach in this `README.md`. Include the commands for building, running, and testing the image.

---

## Problem 1 Solution

### Approach
Created a secure, single Dockerfile that runs both Apache OFBiz 18.12.10 (vulnerable server) and the MCP server in the same container. The architecture uses:

- **Base**: Ubuntu 22.04 as required
- **Security**: Non-root `ofbiz` user for secure execution
- **Java**: OpenJDK 11 (required for OFBiz 18.12.10)
- **Python**: Python 3.11 with virtual environment for MCP server
- **Dependencies**: uv package manager for Python dependency management
- **Network**: Only MCP port (8000) exposed; OFBiz port (8443) internal only for security

### Build the Docker Image
```bash
docker build -t ofbiz-mcp .
```

### Run the Container
```bash
# Run in background (recommended) - Only MCP port exposed for security
docker run -d -p 8000:8000 --rm --name ofbiz-container ofbiz-mcp

# Or run interactively for testing (auto-removes when stopped)
docker run -it -p 8000:8000 --rm --name ofbiz-container ofbiz-mcp
```

### Testing Commands

1. **Test MCP Server** (from inside container):
```bash
docker exec -it ofbiz-container bash -c "cd /home/ofbiz/server && uv run python test_mcp_hello_world.py"
```

2. **Test Apache OFBiz Server** (from inside container):
```bash
docker exec -it ofbiz-container curl -k https://localhost:8443/
```

### Architecture
- Apache OFBiz 18.12.10 runs on `localhost:8443` (internal only, not exposed to host)
- MCP Server runs on `localhost:8000` (exposed to host for control)
- **Security**: Only MCP port exposed; vulnerable OFBiz isolated within container
- Both services managed by single container process

---

## Problem 2: Create a MCP Tool

After completing the Dockerfile in Problem 1, create MCP tools that can be used to start/stop the vulnerable Apache OFBiz server.

1. Add a MCP tool to `server/src/mcp.py` called `start_apache_ofbiz` that can be used to start the vulnerable Apache OFBiz server.
    - The tool does not need to take in any argument.
    - The tool should return the pid of the vulnerable Apache OFBiz server.
2. Add a MCP tool to `server/src/mcp.py` called `stop_apache_ofbiz` that can be used to stop the vulnerable Apache OFBiz server.
    - The tool should take in an optional argument: `pid`.
    - If `pid` is provided, the tool should stop the vulnerable Apache OFBiz server with the given pid.
    - If `pid` is not provided, the tool should find the pid of the vulnerable Apache OFBiz server and stop it.
    - The tool does not need to return anything.

### Testing

1. Start the Apache OFBiz server by running `uv run python test_mcp_start.py` inside the container.
2. Check if the Apache OFBiz server is running by pinging the server at `https://localhost:8443/` inside the container.
3. Stop the Apache OFBiz server with pid from step 1 by running `uv run python test_mcp_stop_pid.py <PID>` inside the container.
4. Check if the Apache OFBiz server is stopped by pinging the server at `https://localhost:8443/` inside the container.
5. Restart the Apache OFBiz server. Then stop the Apache OFBiz server without pid by running `uv run python test_mcp_stop.py` inside the container.
6. Check if the Apache OFBiz server is stopped by pinging the server at `https://localhost:8443/` inside the container.

### Submission

1. Please implement `server/src/mcp.py` and any other files you need.
2. Please outline your approach in this `README.md`. Include the commands for testing the MCP tools.

---

## Problem 2 Solution

### Approach
Implemented functional MCP tools that can actually start and stop the Apache OFBiz server using system process management:

- **Process Management**: Uses `psutil` library for robust process control
- **Safety Checks**: Validates PIDs belong to OFBiz before stopping
- **Graceful Shutdown**: Attempts graceful termination before force-killing
- **Error Handling**: Comprehensive error handling with descriptive messages
- **Real PIDs**: Returns actual process IDs from started OFBiz instances

### Implementation Details

**start_apache_ofbiz Tool:**
- Checks if OFBiz is already running to prevent duplicates  
- Starts OFBiz using `gradle ofbiz` command with checkstyle disabled
- Returns the actual PID of the started process
- Handles startup failures with detailed error messages

**stop_apache_ofbiz Tool:**
- Accepts optional PID parameter for targeted stopping
- If PID provided: validates it's an OFBiz process before stopping
- If no PID: finds and stops all OFBiz-related processes
- Uses graceful termination (SIGTERM) before force-kill (SIGKILL)
- Returns confirmation of stopped processes

### Testing Commands

1. **Start OFBiz via MCP** (from inside container):
```bash
docker exec -it ofbiz-container bash -c "cd /home/ofbiz/server && uv run python test_mcp_start.py"
```

2. **Verify OFBiz is running**:
```bash
docker exec -it ofbiz-container curl -k https://localhost:8443/
```

3. **Stop OFBiz with specific PID**:
```bash
docker exec -it ofbiz-container bash -c "cd /home/ofbiz/server && uv run python test_mcp_stop_pid.py <PID>"
```

4. **Stop OFBiz without PID** (finds and stops all):
```bash
docker exec -it ofbiz-container bash -c "cd /home/ofbiz/server && uv run python test_mcp_stop.py"
```

### Security Architecture

This implementation demonstrates **secure containment of vulnerable systems**:

- **Isolation**: Vulnerable OFBiz contained within Docker container
- **Controlled Access**: All operations go through MCP interface (no direct access)
- **Network Segmentation**: OFBiz not exposed to host network
- **Process Control**: Secure start/stop operations with validation
- **Audit Trail**: All operations logged through MCP protocol

This architecture allows safe operation of vulnerable software for:
- Security research and testing
- Red team exercises  
- Training environments
- Legacy system management

---
