from mcp.server.fastmcp import FastMCP
import subprocess
import os
import psutil
import time

mcp = FastMCP("apache-ofbiz-controller")


@mcp.tool(
    name="hello_world",
    description="Example MCP tool"
)
async def hello_world() -> str:
    return "Hello, World!"


@mcp.tool(
    name="start_apache_ofbiz",
    description="Start the Apache OFBiz server and return its PID"
)
async def start_apache_ofbiz() -> str:
    """Start the Apache OFBiz server and return the PID"""
    try:
        # Check if OFBiz is already running
        for proc in psutil.process_iter(['pid', 'name', 'cmdline']):
            try:
                cmdline = proc.info['cmdline']
                if (cmdline and any('apache-ofbiz' in arg.lower()
                                    for arg in cmdline)):
                    pid = proc.info['pid']
                    return f"OFBiz already running with PID: {pid}"
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                continue
        
        # Start OFBiz in background
        ofbiz_home = "/opt/apache-ofbiz-18.12.10"
        cmd = ["gradle", "ofbiz", "-x", "checkstyleMain",
               "-x", "checkstyleTest"]
        
        # Start the process
        process = subprocess.Popen(
            cmd,
            cwd=ofbiz_home,
            stdout=subprocess.DEVNULL,  # Avoid pipe leakage
            stderr=subprocess.PIPE,
            preexec_fn=os.setsid  # Create new process group
        )
        
        # Give it a moment to start
        time.sleep(2)
        
        # Check if process is still running
        if process.poll() is None:
            return str(process.pid)
        else:
            # Properly read and close stderr
            try:
                _, stderr = process.communicate(timeout=5)
                error_msg = (stderr.decode()[:200] if stderr
                             else "No error output")
            except subprocess.TimeoutExpired:
                process.kill()
                error_msg = "Process startup timeout"
            return (f"Failed to start OFBiz. Exit code: "
                    f"{process.returncode}. Error: {error_msg}")
            
    except Exception as e:
        return f"Error starting Apache OFBiz: {str(e)}"


@mcp.tool(
    name="stop_apache_ofbiz",
    description="Stop the Apache OFBiz server. Optionally specify PID."
)
async def stop_apache_ofbiz(pid: int | None = None) -> str:
    """Stop the Apache OFBiz server"""
    try:
        if pid is not None:
            # Stop specific PID
            try:
                # Check if process exists and is OFBiz-related
                proc = psutil.Process(pid)
                cmdline = proc.cmdline()
                
                is_ofbiz = any(('apache-ofbiz' in arg.lower() or
                                'gradle' in arg.lower()) for arg in cmdline)
                if not is_ofbiz:
                    return f"PID {pid} does not appear to be an OFBiz process"
                
                # Try graceful shutdown first
                proc.terminate()
                try:
                    proc.wait(timeout=10)
                    return f"Successfully stopped OFBiz process {pid}"
                except psutil.TimeoutExpired:
                    # Force kill if graceful shutdown failed
                    proc.kill()
                    proc.wait()  # Ensure it's dead
                    return f"Force killed OFBiz process {pid}"
                    
            except psutil.NoSuchProcess:
                return f"Process with PID {pid} not found"
            except psutil.AccessDenied:
                return f"Access denied when trying to stop PID {pid}"
        else:
            # Find and stop all OFBiz processes
            stopped_pids = []
            for proc in psutil.process_iter(['pid', 'name', 'cmdline']):
                try:
                    cmdline = proc.info['cmdline']
                    cmdline_str = ' '.join(cmdline).lower()
                    if (cmdline and any(('apache-ofbiz' in arg.lower() or
                                         ('gradle' in arg.lower() and
                                          'ofbiz' in cmdline_str))
                                        for arg in cmdline)):
                        pid = proc.info['pid']
                        proc.terminate()
                        try:
                            proc.wait(timeout=5)
                            stopped_pids.append(pid)
                        except psutil.TimeoutExpired:
                            proc.kill()
                            try:
                                proc.wait(timeout=2)
                            except psutil.TimeoutExpired:
                                pass  # Process might be already dead
                            stopped_pids.append(pid)
                except (psutil.NoSuchProcess, psutil.AccessDenied):
                    continue
            
            if stopped_pids:
                pids_str = ', '.join(map(str, stopped_pids))
                return f"Stopped OFBiz processes: {pids_str}"
            else:
                return "No OFBiz processes found to stop"
                
    except Exception as e:
        return f"Error stopping Apache OFBiz: {str(e)}"


def main():
    # Run with HTTP transport on port 8000
    mcp.run(transport="streamable-http")
