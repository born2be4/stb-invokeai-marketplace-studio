---
name: stb-invokeai-marketplace-studio
description: Use when agents need to turn one reference product image into layered marketplace cards, build or validate InvokeAI .invk Canvas projects, run WB Cover Factory A-E, or operate the STB MCP server.
---

# STB InvokeAI Marketplace Studio

## Contract

One reference produces baseline A and four creative variants B-E. Every generated variant is an InvokeAI 6.13 `.invk` project with five layers: Background, Product, Headline, Supporting Text, and Accent.

The Product layer must use the extracted source pixels. Generate backgrounds only; never ask the image API to redraw the SKU. Keep typography and accents deterministic so designers can edit them independently.

The production template is Wildberries portrait `3:4` at `1200x1600`. The visible alpha bounds of the complete product must occupy at least `50%` of canvas height. Measure the rendered Product layer; a configured scale value is not proof of compliance. Keep the SKU fully visible and never crop it to pass this check.

## Agent Rules

1. Treat authenticated `/v1/models` as the model source of truth. Default to `openai/gpt-image-2` only when that exact ID is available.
2. Never print API keys, `api_keys.yaml`, bearer headers, or secret values. Report only whether configuration exists.
3. Use `--offline` for CI and structural tests. A paid provider run requires an explicit user request.
4. Reuse completed B-E variants unless regeneration is explicitly requested.
5. Validate every `.invk` before presenting it. Expected size is 1200x1600 (`3:4`), expected layer count is five, and Product height must be at least 50%.
6. Preserve baseline A unchanged and retain prompt, source hash, preview, and project lineage.
7. Require designer review before Wildberries publication. Check SKU fidelity, readable claims, forbidden claims, safe areas, and the stated test hypothesis.

## Commands

```bash
PYTHONPATH=src python -m stb_studio build \
  --reference /path/product.png \
  --output /path/job \
  --title "PRIMARY BENEFIT" \
  --subtitle "Supporting proof" \
  --badge "NEW" \
  --invokeai-root /home/codex/workspace/invokeai

PYTHONPATH=src python -m stb_studio validate-invk /path/job/B-lifestyle/B-lifestyle.invk
PYTHONPATH=src python -m stb_studio validate-job /path/job/job.json
PYTHONPATH=src python -m stb_studio install-canvas \
  /path/job/B-lifestyle/B-lifestyle.invk \
  --backup /path/job/canvas-backup.json
```

Use the MCP tools `stb_build_layered_cards`, `stb_validate_invk`, `stb_validate_job`, `stb_list_outputs`, and `stb_install_canvas` when the server is available.
