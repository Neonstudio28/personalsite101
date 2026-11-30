"""MCP server that exposes a small, safe Blender scene control surface.

Run this file with a Python environment that has the official MCP SDK:
    pip install "mcp[cli]"
    python blender_mcp_server.py

The MCP host starts this process over stdio. Blender itself runs
blender_bridge.py and listens on localhost:8765.
"""

from __future__ import annotations

import json
import os
import sys
import urllib.error
import urllib.request
from typing import Any

from mcp.server import MCPServer


BRIDGE_URL = os.environ.get("BLENDER_BRIDGE_URL", "http://127.0.0.1:8765")


def _bridge_request(operation: str, params: dict[str, Any] | None = None) -> dict[str, Any]:
    payload = json.dumps({"operation": operation, "params": params or {}}).encode("utf-8")
    request = urllib.request.Request(
        f"{BRIDGE_URL}/rpc",
        data=payload,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=35) as response:
            body = json.loads(response.read().decode("utf-8"))
    except urllib.error.URLError as exc:
        raise RuntimeError(
            "Blender is not reachable. Install/enable blender_bridge.py and start Blender's bridge."
        ) from exc
    except json.JSONDecodeError as exc:
        raise RuntimeError("Blender returned invalid JSON") from exc

    if not body.get("ok"):
        raise RuntimeError(str(body.get("error", "Blender request failed")))
    return body["result"]


mcp = MCPServer("Blender MCP")


@mcp.tool()
def blender_status() -> dict[str, Any]:
    """Return the current Blender file, render engine, frame, and selection."""
    return _bridge_request("scene_summary")


@mcp.tool()
def list_blender_objects() -> dict[str, Any]:
    """List objects in the current Blender file with transforms and visibility."""
    return _bridge_request("list_objects")


@mcp.tool()
def create_blender_primitive(
    primitive: str = "cube",
    name: str = "",
    location: list[float] | None = None,
    rotation: list[float] | None = None,
    scale: list[float] | None = None,
) -> dict[str, Any]:
    """Create a mesh primitive. Rotation values are radians."""
    return _bridge_request(
        "create_primitive",
        {
            "primitive": primitive,
            "name": name or f"MCP_{primitive.title()}",
            "location": location or [0, 0, 0],
            "rotation": rotation or [0, 0, 0],
            "scale": scale or [1, 1, 1],
        },
    )


@mcp.tool()
def set_blender_object_transform(
    name: str,
    location: list[float] | None = None,
    rotation: list[float] | None = None,
    scale: list[float] | None = None,
) -> dict[str, Any]:
    """Update any combination of an object's location, rotation, and scale."""
    params: dict[str, Any] = {"name": name}
    if location is not None:
        params["location"] = location
    if rotation is not None:
        params["rotation"] = rotation
    if scale is not None:
        params["scale"] = scale
    return _bridge_request("set_object_transform", params)


@mcp.tool()
def delete_blender_object(name: str) -> dict[str, Any]:
    """Delete one named Blender object. This cannot be undone by the MCP server."""
    return _bridge_request("delete_object", {"name": name})


@mcp.tool()
def save_blender_file(filepath: str) -> dict[str, Any]:
    """Save the current Blender file to an explicit local path."""
    return _bridge_request("save_blend", {"filepath": filepath})


if __name__ == "__main__":
    # MCP stdio owns stdout. Keep diagnostics on stderr only.
    print(f"Blender MCP connecting to {BRIDGE_URL}", file=sys.stderr)
    mcp.run(transport="stdio")
