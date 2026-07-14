# Workflow

## Install

Use Ubuntu WSL2 and clone the public application repository:

```bash
git clone https://github.com/born2be4/stb-invokeai-marketplace-studio.git
cd stb-invokeai-marketplace-studio
bash scripts/install-invokeai.sh
bash scripts/start-invokeai.sh
```

Keep the application source and public settings in Git. Keep API credentials and generated `outputs/` local.

## Build From One Reference

```bash
PYTHONPATH=src /home/codex/workspace/invokeai/.venv/bin/python -m stb_studio build \
  --reference /path/product.png \
  --output outputs/my-job \
  --title "PRIMARY BENEFIT" \
  --subtitle "Supporting proof" \
  --badge "NEW" \
  --invokeai-root /home/codex/workspace/invokeai
```

Use `--offline` first. Existing valid backgrounds must be reused when fixing Product scale, typography, layout, or metadata. Use `--force` only when the user explicitly wants new generated backgrounds.

## Layer And Marketplace Rules

1. Preserve an unchanged baseline A.
2. Build B-E as five-layer `.invk` projects.
3. Keep Product from the reference cutout; use the model for backgrounds only.
4. Use `1200x1600`, `3:4` for the WB production template.
5. Require visible Product height `>= 50%`; measure alpha bounds after composition.
6. Keep the full SKU visible and undistorted.
7. Keep text concise, high contrast, inside safe areas, and editable on separate layers.
8. Do not add unsupported specifications, prices, discounts, contacts, links, QR codes, certificates, or guarantees.
9. Keep prompt, source hash, metadata, preview, layers, and project lineage.

## Validate And Open

```bash
PYTHONPATH=src /home/codex/workspace/invokeai/.venv/bin/python -m stb_studio validate-job outputs/my-job/job.json
PYTHONPATH=src /home/codex/workspace/invokeai/.venv/bin/python -m stb_studio validate-invk outputs/my-job/B-lifestyle/B-lifestyle.invk
PYTHONPATH=src /home/codex/workspace/invokeai/.venv/bin/python -m stb_studio install-canvas \
  outputs/my-job/B-lifestyle/B-lifestyle.invk \
  --backup outputs/my-job/canvas-backup.json
```

Open `http://localhost:9090/app`. Verify `1200x1600`, `3:4`, and `Raster Layers (5)` in Canvas before handoff.

## Verification

```bash
PYTHONPATH=src /home/codex/workspace/invokeai/.venv/bin/python -m unittest discover -s tests -v
PYTHONPATH=src /home/codex/workspace/invokeai/.venv/bin/python -m compileall -q src mcp scripts
```
