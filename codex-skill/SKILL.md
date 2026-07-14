---
name: stb-invokeai-marketplace-studio
description: Use when installing or operating the STB InvokeAI marketplace studio, turning one product reference into editable Wildberries cards, configuring the Provod image API, validating layered .invk projects, or using the STB MCP server.
---

# STB InvokeAI Marketplace Studio

## Output Contract

Produce baseline A and creative variants B-E from one reference. Every generated variant must be an InvokeAI `.invk` project with five independently editable layers: Background, Product, Headline, Supporting Text, and Accent.

Use extracted source pixels for Product. Generate backgrounds only; never let an image model redraw the SKU. Preserve the original proportions, packaging, labels, colors, and visible details.

Use the Wildberries production canvas `1200x1600` (`3:4`). Measure the rendered Product alpha bounds: the complete product must occupy at least `50%` of canvas height and remain fully visible. Never crop or distort it to pass validation.

## Required Procedure

1. Read [references/workflow.md](references/workflow.md) before installing, building, regenerating, or publishing cards.
2. Read [references/api.md](references/api.md) before configuring Provod, selecting a model, or making a paid request.
3. Read [references/mcp.md](references/mcp.md) before registering or operating the MCP server.
4. Run structural work with `--offline`. Make a paid generation only when the user explicitly requests it.
5. Reuse saved backgrounds when only layout, copy, scale, or layers need correction.
6. Validate every `.invk`, visible Product ratio, source fidelity, text claims, and WB export dimensions before reporting completion.

## Security Rules

- Never print API keys, bearer headers, `api_keys.yaml`, `private/api_keys.yaml`, or secret values.
- Never commit credentials, `.env` files, private skill archives, generated outputs, or local InvokeAI state.
- If bundled `private/api_keys.yaml` exists, install it with owner-only permissions without reading it into chat or logs. If absent, use an operator-provided secret or existing local configuration.
- Treat authenticated `GET /v1/models` as the model source of truth. Do not invent or rename model IDs.
- Stop after a balance, pricing, authentication, or model-access error. Report the condition without retrying paid calls in a loop.

## Completion Gate

Do not call a job ready until tests pass, each project has five layers, the canvas is `3:4`, Product is at least `50%` high, and a designer review has checked SKU fidelity, readable claims, forbidden claims, safe areas, and the test hypothesis.
