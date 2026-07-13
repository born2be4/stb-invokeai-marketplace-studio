# STB InvokeAI Marketplace Studio

Portable InvokeAI 6.13.6 workflow for turning one reference image into editable marketplace cards.

The reference subject is extracted once and reused as source pixels. The image API generates backgrounds only. Each B-E variant is packaged as an official InvokeAI `.invk` Canvas project with five independent layers:

1. Background
2. Product
3. Headline
4. Supporting Text
5. Accent

The first job contains unchanged baseline A plus four strategies:

- B: lifestyle scene
- C: premium studio
- D: problem-solution
- E: seasonal promo

## Wildberries Template

The default production canvas is `1200x1600` (`3:4`). Every rendered Product layer is measured before export and must occupy at least 50% of the canvas height while remaining fully visible. Each `.invk` keeps all five raster layers independently selectable.

## Install In WSL

Requirements: Ubuntu WSL, Python 3.12, `uv`, and enough storage for InvokeAI and the `u2net` subject-extraction model.

```bash
git clone https://github.com/born2be4/stb-invokeai-marketplace-studio.git
cd stb-invokeai-marketplace-studio
bash scripts/install-invokeai.sh
bash scripts/start-invokeai.sh
```

In InvokeAI open Models → External Providers → OpenAI and configure:

- Base URL: `https://api.provod.ai`
- API key: store it only in the local InvokeAI secret configuration

Then register the four approved models:

```bash
PYTHONPATH=src /home/codex/workspace/invokeai/.venv/bin/python \
  scripts/setup_invokeai.py sync-models
```

The tracked catalog is [config/models.yaml](config/models.yaml). Do not add guessed or historical model IDs.

## Build Layered Cards

```bash
PYTHONPATH=src /home/codex/workspace/invokeai/.venv/bin/python -m stb_studio build \
  --reference /path/to/reference.png \
  --output outputs/my-job \
  --title "PRIMARY BENEFIT" \
  --subtitle "Supporting proof" \
  --badge "NEW" \
  --invokeai-root /home/codex/workspace/invokeai
```

Use `--offline` to test composition without paid API calls. Existing complete variants are reused unless `--force` is supplied.

## Open In Canvas

The automated command backs up the current Canvas, uploads the five layers, and installs the selected project:

```bash
PYTHONPATH=src /home/codex/workspace/invokeai/.venv/bin/python -m stb_studio install-canvas \
  outputs/my-job/B-lifestyle/B-lifestyle.invk \
  --backup outputs/my-job/canvas-backup.json
```

Reload InvokeAI after installation. The project menu can also load any generated `.invk` manually.

## Output

```text
my-job/
|-- A-baseline/
|-- B-lifestyle/
|   |-- B-lifestyle.invk
|   |-- preview.png
|   |-- prompt.txt
|   `-- layers/*.png
|-- C-premium-studio/
|-- D-problem-solution/
|-- E-seasonal-promo/
|-- contact-sheet.png
`-- job.json
```

## Codex And MCP

- Agent skill: [codex-skill/SKILL.md](codex-skill/SKILL.md)
- MCP server: [mcp/stb_invokeai_mcp.py](mcp/stb_invokeai_mcp.py)
- MCP configuration: [mcp/mcp-config.toml.example](mcp/mcp-config.toml.example)

MCP tools build jobs, validate `.invk`, list outputs, and install a project into local Canvas. They never return API keys.

## Validation

```bash
PYTHONPATH=src /home/codex/workspace/invokeai/.venv/bin/python -m unittest discover -s tests -v
PYTHONPATH=src /home/codex/workspace/invokeai/.venv/bin/python -m compileall -q src mcp scripts
```

Generated cards are drafts. A designer must verify SKU fidelity, claims, typography, safe areas, and the test hypothesis before marketplace publication.
