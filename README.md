# Blender MCP

A small local bridge that lets an MCP host inspect and edit a running Blender scene.

## What it exposes

- `blender_status` — current file, frame, engine, and selection
- `list_blender_objects` — object names, types, transforms, and visibility
- `create_blender_primitive` — cube, sphere, cylinder, cone, torus, or plane
- `set_blender_object_transform` — update location, rotation, or scale
- `delete_blender_object` — delete one named object
- `save_blender_file` — save to an explicit path

The bridge binds to `127.0.0.1` only. It deliberately does not expose arbitrary
Python execution.

## Setup

1. In Blender, open `Edit > Preferences > Add-ons > Install...` and choose
   `blender_bridge.py`. Enable it. The add-on starts on port `8765`.
2. In a separate terminal, from this folder, install the official MCP Python SDK:

   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   pip install -r requirements.txt
   ```

3. Register the MCP server with your host. A generic JSON configuration is:

   ```json
   {
     "mcpServers": {
       "blender": {
         "command": "/absolute/path/to/.venv/bin/python",
         "args": ["/absolute/path/to/blender_mcp_server.py"]
       }
     }
   }
   ```

4. Restart or refresh the MCP host, then try: “Create a cube named Hero at the
   origin and list the scene objects.”

## Quick smoke test

Before connecting an MCP host, check that Blender is listening:

```bash
curl http://127.0.0.1:8765/health
```

Expected response:

```json
{"ok":true,"service":"blender-mcp-bridge"}
```

## Safety notes

- Only localhost can reach the bridge by default.
- Keep the bridge off when you are not using it.
- `delete_blender_object` and `save_blender_file` change local state; review tool
  calls in your MCP host before allowing them.
- The add-on queues HTTP requests and applies `bpy` changes through Blender's
  timer callback on the main thread.
