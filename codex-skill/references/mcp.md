# MCP Server

The repository includes `mcp/stb_invokeai_mcp.py`. Register it after cloning the public repository and installing dependencies.

```toml
[mcp_servers.stb_invokeai_marketplace]
command = "wsl.exe"
args = [
  "-d", "Ubuntu-24.04",
  "-u", "codex",
  "--cd", "/path/to/stb-invokeai-marketplace-studio",
  "--",
  "/home/codex/workspace/invokeai/.venv/bin/python",
  "mcp/stb_invokeai_mcp.py"
]
startup_timeout_sec = 15
tool_timeout_sec = 900
```

Replace `/path/to/stb-invokeai-marketplace-studio` with the WSL path to the clone. Restart Codex after changing MCP configuration.

Available tools:

- `stb_build_layered_cards`: build baseline A and layered B-E cards from one reference.
- `stb_validate_invk`: validate one InvokeAI Canvas project.
- `stb_validate_job`: validate a job manifest.
- `stb_list_outputs`: list previews and `.invk` files.
- `stb_install_canvas`: back up Canvas and install a layered project.

Use `offline: true` for structural tests. A non-offline build may call a paid external image API and therefore requires explicit user intent. MCP results must never include secret values.
