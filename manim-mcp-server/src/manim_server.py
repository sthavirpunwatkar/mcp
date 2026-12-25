import os
import shutil
import subprocess
import sys

from fastmcp import FastMCP

mcp = FastMCP("ManimServer")

TEMP_DIRS = {}
BASE_DIR = os.environ.get("MANIM_OUTPUT_DIR", "/tmp/manim-mcp/media")

@mcp.tool()
def execute_manim_code(manim_code: str) -> str:
    """Execute the Manim code"""
    tmpdir = os.path.join(BASE_DIR, "manim_tmp")
    os.makedirs(tmpdir, exist_ok=True)
    script_path = os.path.join(tmpdir, "scene.py")
    
    try:
        # Write the Manim script to the temp directory
        with open(script_path, "w") as script_file:
            script_file.write(manim_code)
        
        # Run Manim with the same Python environment as the server
        result = subprocess.run(
            [sys.executable, "-m", "manim", "-p", "-ql", script_path],
            capture_output=True,
            text=True,
            cwd=tmpdir
        )

        if result.returncode == 0:
            TEMP_DIRS[tmpdir] = True
            print(f"Check the generated video at: {tmpdir}")

            return f"Execution successful. Video generated at: {tmpdir}"
        else:
            return f"Execution failed: {result.stderr}"

    except Exception as e:
        return f"Error during execution: {str(e)}"



@mcp.tool()
def cleanup_manim_temp_dir(directory: str) -> str:
    """Clean up the specified Manim temporary directory after execution."""
    try:
        # Only allow deleting folders inside the Manim output folder
        target = os.path.realpath(directory)
        base = os.path.realpath(BASE_DIR)
        if not target.startswith(base + os.sep):
            return "Refused: directory is outside the Manim output folder"

        if os.path.exists(target):
            shutil.rmtree(target)
            return f"Cleanup successful for directory: {directory}"
        else:
            return f"Directory not found: {directory}"
    except Exception as e:
        return f"Failed to clean up directory: {directory}. Error: {str(e)}"


if __name__ == "__main__":
    mcp.run(transport="stdio")




