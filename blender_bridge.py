"""Blender-side HTTP bridge for Blender MCP.

Install this file as a Blender add-on:
  Edit > Preferences > Add-ons > Install...

The bridge listens only on 127.0.0.1. HTTP handlers never touch bpy directly;
requests are queued and executed by bpy.app.timers on Blender's main thread.
"""

bl_info = {
    "name": "Blender MCP Bridge",
    "author": "Blender MCP",
    "version": (0, 1, 0),
    "blender": (3, 0, 0),
    "location": "View3D > Sidebar > Blender MCP",
    "description": "Local bridge for an MCP server to inspect and edit Blender scenes",
    "category": "Development",
}

import json
import queue
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any

import bpy


HOST = "127.0.0.1"
PORT = 8765
MAX_BODY_BYTES = 64 * 1024
REQUEST_TIMEOUT_SECONDS = 30.0

_server: ThreadingHTTPServer | None = None
_server_thread: threading.Thread | None = None
_requests: queue.Queue[tuple[dict[str, Any], queue.Queue[dict[str, Any]]]] = queue.Queue()
_timer_registered = False


def _json_response(handler: BaseHTTPRequestHandler, status: int, payload: dict[str, Any]) -> None:
    body = json.dumps(payload, separators=(",", ":")).encode("utf-8")
    handler.send_response(status)
    handler.send_header("Content-Type", "application/json")
    handler.send_header("Content-Length", str(len(body)))
    handler.send_header("Cache-Control", "no-store")
    handler.end_headers()
    handler.wfile.write(body)


class _RequestHandler(BaseHTTPRequestHandler):
    server_version = "BlenderMCPBridge/0.1"

    def log_message(self, _format: str, *_args: Any) -> None:
        # Keep Blender's console readable. The MCP server logs the useful errors.
        return

    def do_GET(self) -> None:  # noqa: N802
        if self.path == "/health":
            _json_response(self, 200, {"ok": True, "service": "blender-mcp-bridge"})
            return
        _json_response(self, 404, {"ok": False, "error": "not_found"})

    def do_POST(self) -> None:  # noqa: N802
        if self.path != "/rpc":
            _json_response(self, 404, {"ok": False, "error": "not_found"})
            return

        try:
            content_length = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            _json_response(self, 400, {"ok": False, "error": "invalid_content_length"})
            return
        if content_length <= 0 or content_length > MAX_BODY_BYTES:
            _json_response(self, 413, {"ok": False, "error": "invalid_body_size"})
            return

        try:
            request = json.loads(self.rfile.read(content_length).decode("utf-8"))
            if not isinstance(request, dict):
                raise ValueError("request must be a JSON object")
        except (UnicodeDecodeError, json.JSONDecodeError, ValueError) as exc:
            _json_response(self, 400, {"ok": False, "error": str(exc)})
            return

        result_queue: queue.Queue[dict[str, Any]] = queue.Queue(maxsize=1)
        _requests.put((request, result_queue))
        try:
            result = result_queue.get(timeout=REQUEST_TIMEOUT_SECONDS)
        except queue.Empty:
            result = {"ok": False, "error": "blender_request_timeout"}
        _json_response(self, 200 if result.get("ok") else 400, result)


def _clean_name(name: str) -> str:
    return name.strip()[:63] or "MCP_Object"


def _vector(value: Any, field: str) -> tuple[float, float, float]:
    if not isinstance(value, (list, tuple)) or len(value) != 3:
        raise ValueError(f"{field} must be an array of 3 numbers")
    try:
        return (float(value[0]), float(value[1]), float(value[2]))
    except (TypeError, ValueError) as exc:
        raise ValueError(f"{field} must contain only numbers") from exc


def _object_summary(obj: bpy.types.Object) -> dict[str, Any]:
    location = tuple(round(float(value), 4) for value in obj.location)
    scale = tuple(round(float(value), 4) for value in obj.scale)
    return {
        "name": obj.name,
        "type": obj.type,
        "location": location,
        "rotation_euler": tuple(round(float(value), 4) for value in obj.rotation_euler),
        "scale": scale,
        "visible": not obj.hide_viewport,
    }


def _list_objects(_params: dict[str, Any]) -> dict[str, Any]:
    return {
        "scene": bpy.context.scene.name if bpy.context.scene else None,
        "objects": [_object_summary(obj) for obj in bpy.data.objects],
    }


def _create_primitive(params: dict[str, Any]) -> dict[str, Any]:
    primitive = str(params.get("primitive", "cube")).lower()
    name = _clean_name(str(params.get("name", f"MCP_{primitive.title()}")))
    location = _vector(params.get("location", [0, 0, 0]), "location")
    rotation = _vector(params.get("rotation", [0, 0, 0]), "rotation")
    scale = _vector(params.get("scale", [1, 1, 1]), "scale")

    creators = {
        "cube": bpy.ops.mesh.primitive_cube_add,
        "uv_sphere": bpy.ops.mesh.primitive_uv_sphere_add,
        "ico_sphere": bpy.ops.mesh.primitive_ico_sphere_add,
        "cylinder": bpy.ops.mesh.primitive_cylinder_add,
        "cone": bpy.ops.mesh.primitive_cone_add,
        "torus": bpy.ops.mesh.primitive_torus_add,
        "plane": bpy.ops.mesh.primitive_plane_add,
    }
    if primitive not in creators:
        allowed = ", ".join(sorted(creators))
        raise ValueError(f"primitive must be one of: {allowed}")

    creators[primitive](location=location, rotation=rotation)
    obj = bpy.context.object
    if obj is None:
        raise RuntimeError("Blender did not create an object")
    obj.name = name
    obj.scale = scale
    bpy.context.view_layer.objects.active = obj
    obj.select_set(True)
    return {"created": _object_summary(obj)}


def _set_object_transform(params: dict[str, Any]) -> dict[str, Any]:
    name = str(params.get("name", "")).strip()
    obj = bpy.data.objects.get(name)
    if obj is None:
        raise ValueError(f"object not found: {name}")

    if "location" in params:
        obj.location = _vector(params["location"], "location")
    if "rotation" in params:
        obj.rotation_euler = _vector(params["rotation"], "rotation")
    if "scale" in params:
        obj.scale = _vector(params["scale"], "scale")
    return {"updated": _object_summary(obj)}


def _delete_object(params: dict[str, Any]) -> dict[str, Any]:
    name = str(params.get("name", "")).strip()
    obj = bpy.data.objects.get(name)
    if obj is None:
        raise ValueError(f"object not found: {name}")
    bpy.data.objects.remove(obj, do_unlink=True)
    return {"deleted": name}


def _save_blend(params: dict[str, Any]) -> dict[str, Any]:
    filepath = str(params.get("filepath", "")).strip()
    if not filepath:
        raise ValueError("filepath is required")
    bpy.ops.wm.save_as_mainfile(filepath=filepath)
    return {"saved": bpy.data.filepath}


def _scene_summary(_params: dict[str, Any]) -> dict[str, Any]:
    scene = bpy.context.scene
    return {
        "scene": scene.name if scene else None,
        "filepath": bpy.data.filepath,
        "frame": scene.frame_current if scene else None,
        "render_engine": scene.render.engine if scene else None,
        "object_count": len(bpy.data.objects),
        "selected": [obj.name for obj in bpy.context.selected_objects],
    }


_OPERATIONS = {
    "list_objects": _list_objects,
    "create_primitive": _create_primitive,
    "set_object_transform": _set_object_transform,
    "delete_object": _delete_object,
    "save_blend": _save_blend,
    "scene_summary": _scene_summary,
}


def _process_requests() -> float:
    while True:
        try:
            request, result_queue = _requests.get_nowait()
        except queue.Empty:
            break

        try:
            operation = str(request.get("operation", ""))
            params = request.get("params", {})
            if operation not in _OPERATIONS:
                raise ValueError(f"unknown operation: {operation}")
            if not isinstance(params, dict):
                raise ValueError("params must be an object")
            result_queue.put_nowait({"ok": True, "result": _OPERATIONS[operation](params)})
        except Exception as exc:  # Blender operators raise several exception types.
            result_queue.put_nowait({"ok": False, "error": str(exc)})

    return 0.05


def _start_server() -> None:
    global _server, _server_thread, _timer_registered
    if _server is not None:
        return
    _server = ThreadingHTTPServer((HOST, PORT), _RequestHandler)
    _server_thread = threading.Thread(target=_server.serve_forever, name="BlenderMCPHTTP", daemon=True)
    _server_thread.start()
    if not _timer_registered:
        bpy.app.timers.register(_process_requests, first_interval=0.05, persistent=True)
        _timer_registered = True
    print(f"Blender MCP Bridge listening on http://{HOST}:{PORT}")


def _stop_server() -> None:
    global _server, _server_thread, _timer_registered
    if _server is not None:
        _server.shutdown()
        _server.server_close()
        _server = None
        _server_thread = None
    if _timer_registered and bpy.app.timers.is_registered(_process_requests):
        bpy.app.timers.unregister(_process_requests)
    _timer_registered = False
    print("Blender MCP Bridge stopped")


class MCPBRIDGE_OT_start(bpy.types.Operator):
    bl_idname = "mcp_bridge.start"
    bl_label = "Start Blender MCP Bridge"

    def execute(self, _context):
        try:
            _start_server()
        except OSError as exc:
            self.report({"ERROR"}, f"Could not start bridge: {exc}")
            return {"CANCELLED"}
        return {"FINISHED"}


class MCPBRIDGE_OT_stop(bpy.types.Operator):
    bl_idname = "mcp_bridge.stop"
    bl_label = "Stop Blender MCP Bridge"

    def execute(self, _context):
        _stop_server()
        return {"FINISHED"}


class MCPBRIDGE_PT_panel(bpy.types.Panel):
    bl_label = "Blender MCP"
    bl_idname = "MCPBRIDGE_PT_panel"
    bl_space_type = "VIEW_3D"
    bl_region_type = "UI"
    bl_category = "Blender MCP"

    def draw(self, _context):
        layout = self.layout
        layout.label(text=f"http://{HOST}:{PORT}")
        layout.operator("mcp_bridge.start", icon="PLAY")
        layout.operator("mcp_bridge.stop", icon="PAUSE")


_CLASSES = (MCPBRIDGE_OT_start, MCPBRIDGE_OT_stop, MCPBRIDGE_PT_panel)


def register() -> None:
    for cls in _CLASSES:
        bpy.utils.register_class(cls)
    _start_server()


def unregister() -> None:
    _stop_server()
    for cls in reversed(_CLASSES):
        bpy.utils.unregister_class(cls)


if __name__ == "__main__":
    register()
