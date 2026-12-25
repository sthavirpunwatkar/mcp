import sys
from pathlib import Path

# Make the server code in src/ importable
sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))

from manim_server import mcp


def main():
    mcp.run(transport="stdio")


if __name__ == "__main__":
    main()
