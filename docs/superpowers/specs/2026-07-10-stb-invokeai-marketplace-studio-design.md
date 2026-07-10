# STB InvokeAI Marketplace Studio

## Context

STB is the local InvokeAI-based image studio prepared for marketplace designers. The current working installation runs InvokeAI 6.13.6 in Ubuntu WSL, connects to the Provod OpenAI-compatible image API, registers only models exposed by the authenticated API catalog, and includes local compatibility fixes for prefixed model IDs, image-generation timeouts, and external starter-model synchronization.

The private `Deleteallife/wb-ab-ui` repository provides the product logic for infinite Wildberries cover testing. Its first generation round uses one baseline cover and four generated creative strategies. This repository packages that logic as a transferable InvokeAI distribution without forking the full InvokeAI source tree.

## Goal

Create a private companion repository at `born2be4/stb-invokeai-marketplace-studio` that lets another person install the same STB environment and use a ready-made Wildberries cover workflow.

Success means a new Windows user can:

1. Install the pinned InvokeAI version in WSL.
2. Configure an OpenAI-compatible provider without committing secrets.
3. Apply the required compatibility patches idempotently.
4. Register the exact image models available to their API key.
5. Import the `WB Cover Factory v1` workflow.
6. Generate four cover concepts from one source product image.
7. Review a result in InvokeAI Canvas and prepare it for a marketplace test.
8. Connect Codex through the bundled skill and MCP server.

## Non-goals For V1

- Do not fork or redistribute the entire InvokeAI repository.
- Do not automatically upload images to Wildberries.
- Do not automatically declare or apply an A/B-test winner.
- Do not run paid generation during installation or CI.
- Do not expose Provod, OpenAI, WB, or other API keys in Git, logs, examples, or process output.
- Do not promise editable semantic layers from a model-generated flattened image.

## Distribution Strategy

Use a companion distribution pinned to InvokeAI 6.13.6.

The repository owns:

- installation and health-check scripts;
- versioned, idempotent InvokeAI compatibility patches;
- provider and model catalog configuration;
- marketplace prompt templates and workflow manifests;
- the Codex skill and MCP server;
- schema, unit, and installation tests;
- designer operating instructions.

InvokeAI remains an external dependency installed from its official package. Upgrading InvokeAI requires a separate compatibility review and a new patch directory.

## Repository Layout

```text
stb-invokeai-marketplace-studio/
|-- README.md
|-- LICENSE
|-- VERSION
|-- install.ps1
|-- install.sh
|-- config/
|   |-- config.example.yaml
|   `-- models.yaml
|-- scripts/
|   |-- install.py
|   |-- patch_invokeai.py
|   |-- configure_provider.py
|   `-- doctor.py
|-- patches/
|   `-- invokeai-6.13.6/
|-- workflows/
|   `-- wb-cover-factory-v1.json
|-- templates/
|   `-- wb-cover-v1/
|       |-- template.yaml
|       |-- base-prompt.md
|       |-- designer-checklist.md
|       `-- strategies/
|           |-- lifestyle.md
|           |-- premium-studio.md
|           |-- problem-solution.md
|           `-- seasonal-promo.md
|-- codex-skill/
|-- mcp/
|-- tests/
`-- .github/workflows/ci.yml
```

## Provider And Model Rules

The installer treats authenticated `GET /v1/models` as the source of truth. It must not register guessed or historical model IDs.

Initial supported models:

| Model | V1 role | Modes exposed in STB |
| --- | --- | --- |
| `openai/gpt-image-2` | Final SKU-preserving marketplace covers | `txt2img`, `img2img` |
| `google/gemini-3-pro-image` | Optional scene exploration | `txt2img` |
| `google/gemini-3.1-flash-image` | Optional fast scene exploration | `txt2img` |
| `google/gemini-3.1-flash-lite-image` | Optional low-cost drafts | `txt2img` |

GPT Image 2 is the default for the cover workflow because the current Provod integration supports source-image editing and portrait `1024x1536` output. Nano Banana models remain draft-only until their edit endpoint is available and verified.

The provider adapter must recognize provider-prefixed IDs. For example, `openai/gpt-image-2` must receive the GPT Image timeout and provider options that would apply to `gpt-image-2`.

## WB Cover Factory V1

### Inputs

- source product image;
- SKU or product name;
- category;
- primary offer or benefit;
- mandatory marketing text;
- product details that must not change;
- forbidden claims or visual changes;
- brand palette or campaign colors;
- test mode: `explore` or `optimize`.

### Outputs

- A: unchanged baseline cover;
- B: lifestyle scene;
- C: premium studio offer;
- D: problem-solution callouts;
- E: seasonal or promotional concept.

The first batch therefore contains four generated images and five rotation variants including the baseline.

Each generated image must be one portrait Wildberries cover, normally `1024x1536`. Collages, contact sheets, split screens, and multiple variants inside one canvas are rejected.

### Prompt Composition

Every generated prompt contains four layers:

1. Product brief supplied by the designer.
2. Non-negotiable SKU preservation rules.
3. One creative strategy.
4. Output and quality constraints.

SKU preservation covers packaging shape, proportions, material colors, logos, labels, visible product markings, and physical text printed on the product. Marketing overlays from the source are not product identity and may be redesigned.

The `explore` mode changes at least three major visual systems between variants to discover distinct concepts. The `optimize` mode starts from an approved winner and changes one declared variable per round so metric attribution remains possible.

### Designer Checkpoint

Generated images are drafts. Before a variant can be marked ready for testing, a designer verifies:

- the exact SKU is preserved;
- printed product text and branding are not invented;
- mandatory claims are present and readable;
- prohibited claims are absent;
- the product remains the visual hero;
- the portrait dimensions and safe areas are valid;
- there is no collage or accidental duplicate concept;
- the test hypothesis is stated in one sentence.

The selected raster result is sent to InvokeAI Canvas for masking, corrections, and finishing. V1 does not claim that model-generated typography, product cutouts, and backgrounds arrive as separate semantic layers.

## User Workflow

```text
source SKU image
-> product brief
-> choose explore/optimize
-> generate B-E
-> validate four slots
-> designer review
-> send selected result to Canvas
-> approve for WB test
-> export artifact and metadata
```

Generation is resumable per slot. A failed slot can be regenerated without paying for the completed slots again.

## Automation Boundary

V1 automates installation, provider setup, model registration, prompt assembly, four-slot generation, artifact validation, and handoff to the designer.

Future workflow automation may add:

- importing SKU facts and source images from the WB application;
- creating a generation job from a content hypothesis;
- storing the prompt, source, model, and artifact lineage;
- sending approved variants into the WB A/B-test system;
- reading CTR and conversion results;
- passing a verified winner insight into the next `optimize` round.

Human approval remains mandatory before marketplace publication.

## Installation Flow

1. Run environment checks for WSL, Python, storage, and network access.
2. Install pinned InvokeAI 6.13.6 in an isolated root.
3. Apply the matching patch set and verify every patch marker.
4. Configure host and port.
5. Prompt the operator for provider settings through a secret-safe channel.
6. Query the provider model catalog.
7. Register only supported image models and capabilities.
8. Import the workflow and template package.
9. Optionally install the Codex skill and MCP configuration.
10. Start InvokeAI and run non-billable health checks.

Re-running the installer must be safe. Existing user assets, boards, images, and API keys must not be deleted or printed.

## Error Handling

- Missing WSL or Python: stop before creating a partial installation.
- Unsupported InvokeAI version: stop before applying patches.
- Patch drift: report the exact unmatched patch and leave the source unchanged.
- Provider authentication failure: keep the app installed but do not register models.
- Model missing from `/v1/models`: omit it from InvokeAI.
- Image pricing unavailable: report the provider-side blocker.
- Read timeout: use the model-specific timeout after normalizing provider prefixes.
- Source image unavailable or too large: reject the generation before billing.
- Wrong dimensions, landscape result, or unreadable artifact: mark only that slot failed.
- Nano Banana edit unavailable: do not expose reference-image controls for those models.

## Security

- Commit only `.example` configuration files.
- Store API keys in the local secret config with restrictive permissions.
- Mask secrets in command output and test logs.
- Never place an API key in workflow JSON, MCP config, screenshots, fixtures, or GitHub Actions secrets exported as artifacts.
- Paid smoke tests require an explicit local flag and are disabled in CI.

## Verification

CI and local checks cover:

- Python compilation and unit tests;
- patch application and idempotency;
- rejection of unsupported InvokeAI versions;
- model catalog filtering;
- prefixed GPT Image model handling;
- timeout and provider-option forwarding;
- template manifest and workflow schema validation;
- prompt rendering for all four strategies;
- exact output count of four generated slots plus baseline metadata;
- secret-pattern scanning;
- dry-run installation.

API compatibility checks use deliberately invalid image dimensions so they do not generate images or spend balance. A real generation test is manual only.

## Delivery Phases

### Phase 1: Reproducible STB distribution

- repository skeleton;
- pinned installer;
- current Provod compatibility patches;
- exact model synchronization;
- doctor and dry-run checks.

### Phase 2: WB Cover Factory V1

- template manifest;
- four strategy prompts;
- importable InvokeAI workflow;
- designer checklist;
- per-slot regeneration and artifact validation.

### Phase 3: Codex And MCP

- bundled skill;
- MCP tools for status, setup, model checks, template listing, and workflow launch;
- secret-safe configuration example.

### Phase 4: WB Workflow Integration

- job contract compatible with the WB A/B-test service;
- artifact and prompt lineage;
- designer approval state;
- winner feedback into controlled optimization rounds.

## Acceptance Criteria

- A clean installation can be completed from the repository instructions.
- The installer is safe to run twice.
- The app starts and reports a healthy provider configuration without printing secrets.
- Only authenticated API models are registered.
- GPT Image 2 supports portrait `1024x1536` and provider-prefixed IDs.
- `WB Cover Factory v1` renders four distinct prompts and creates four output slots.
- The baseline plus generated outputs are represented as A-E.
- A failed slot can be regenerated independently.
- A designer can send a selected result to Canvas and complete the review checklist.
- CI performs no paid image generation.

## Approved Decisions

- GitHub owner: `born2be4`.
- Repository: `stb-invokeai-marketplace-studio`.
- Initial visibility: private.
- Architecture: companion distribution, not a full InvokeAI fork.
- Pinned InvokeAI version: 6.13.6.
- First production template: `WB Cover Factory v1`.
- First generation batch: one baseline plus four generated strategies.
- Human approval required before publishing to Wildberries.
