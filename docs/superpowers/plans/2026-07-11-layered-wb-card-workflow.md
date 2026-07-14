# Layered WB Card Workflow Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build and verify a workflow that turns one reference image into four editable InvokeAI Canvas projects with separate background, product, typography, and accent layers.

**Architecture:** A Python CLI extracts the subject from the reference, generates or locally synthesizes one background per marketplace strategy, renders deterministic overlay layers, and packages each variant as an official InvokeAI 6.13 `.invk` ZIP project. The provider client is isolated behind an interface so tests and CI never call a paid API, while a real local smoke run can use the existing secret-safe InvokeAI provider configuration.

**Tech Stack:** Python 3.12, Pillow, requests, PyYAML, rembg/ONNX Runtime, pytest, ZIP/JSON `.invk` format, stdio MCP.

---

### Task 1: Package Skeleton And Configuration

**Files:**
- Create: `pyproject.toml`
- Create: `src/stb_studio/__init__.py`
- Create: `src/stb_studio/config.py`
- Create: `tests/test_config.py`
- Create: `config/config.example.yaml`

- [ ] **Step 1: Write failing configuration tests**

```python
def test_environment_overrides_yaml(tmp_path, monkeypatch):
    config_file = tmp_path / "config.yaml"
    config_file.write_text("provider:\n  base_url: https://example.invalid\n  api_key: file-secret\n")
    monkeypatch.setenv("STB_API_KEY", "env-secret")
    config = load_config(config_file)
    assert config.provider.api_key == "env-secret"


def test_config_repr_masks_api_key():
    config = ProviderConfig(base_url="https://api.example", api_key="secret")
    assert "secret" not in repr(config)
```

- [ ] **Step 2: Run tests and verify RED**

Run: `pytest tests/test_config.py -v`
Expected: import failure because `stb_studio.config` does not exist.

- [ ] **Step 3: Implement typed secret-safe configuration**

Implement immutable `ProviderConfig` and `StudioConfig` dataclasses. Load YAML, then override `base_url`, `api_key`, and `model` from `STB_API_BASE_URL`, `STB_API_KEY`, and `STB_MODEL`. Support reading the existing InvokeAI YAML files only through an explicit `--invokeai-root` option, and never print secret values.

- [ ] **Step 4: Run tests and verify GREEN**

Run: `pytest tests/test_config.py -v`
Expected: all configuration tests pass.

### Task 2: Official InvokeAI Project Writer

**Files:**
- Create: `src/stb_studio/invk.py`
- Create: `tests/test_invk.py`

- [ ] **Step 1: Write failing `.invk` structure tests**

```python
def test_write_project_embeds_named_raster_layers(tmp_path, rgba_layer):
    output = tmp_path / "card.invk"
    write_invk_project(
        output,
        project_name="Card B",
        width=1024,
        height=1536,
        layers=[LayerAsset("Background", rgba_layer), LayerAsset("Product", rgba_layer)],
    )
    with ZipFile(output) as archive:
        assert set(archive.namelist()) >= {
            "manifest.json",
            "canvas_state.json",
            "ref_images.json",
            "loras.json",
        }
        state = json.loads(archive.read("canvas_state.json"))
        assert [layer["name"] for layer in state["rasterLayers"]] == ["Background", "Product"]
```

- [ ] **Step 2: Run tests and verify RED**

Run: `pytest tests/test_invk.py -v`
Expected: import failure because `stb_studio.invk` does not exist.

- [ ] **Step 3: Implement version-1 `.invk` writer and validator**

Write a ZIP containing `manifest.json`, `canvas_state.json`, `ref_images.json`, `loras.json`, and `images/*.png`. Each layer is a valid InvokeAI `raster_layer` with one PNG image object, a stable position, opacity, lock state, and unique IDs. Add `validate_invk_project()` to verify dimensions, JSON structure, image references, and transparent layer sizes.

- [ ] **Step 4: Run tests and verify GREEN**

Run: `pytest tests/test_invk.py -v`
Expected: all project writer tests pass.

### Task 3: Layer Composer And Marketplace Strategies

**Files:**
- Create: `src/stb_studio/compose.py`
- Create: `src/stb_studio/strategies.py`
- Create: `templates/wb-cover-v1/template.yaml`
- Create: `templates/wb-cover-v1/strategies/lifestyle.md`
- Create: `templates/wb-cover-v1/strategies/premium-studio.md`
- Create: `templates/wb-cover-v1/strategies/problem-solution.md`
- Create: `templates/wb-cover-v1/strategies/seasonal-promo.md`
- Create: `tests/test_compose.py`

- [ ] **Step 1: Write failing composition tests**

```python
def test_compose_variant_returns_five_full_size_rgba_layers(reference_cutout, background):
    result = compose_variant(reference_cutout, background, strategy=LIFESTYLE, brief=brief())
    assert [layer.name for layer in result.layers] == [
        "Background", "Product", "Headline", "Supporting Text", "Accent",
    ]
    assert all(layer.image.mode == "RGBA" for layer in result.layers)
    assert all(layer.image.size == (1024, 1536) for layer in result.layers)


def test_flattened_preview_preserves_transparent_product_pixels(reference_cutout, background):
    result = compose_variant(reference_cutout, background, strategy=LIFESTYLE, brief=brief())
    assert result.preview.size == (1024, 1536)
    assert result.layers[1].image.getbbox() is not None
```

- [ ] **Step 2: Run tests and verify RED**

Run: `pytest tests/test_compose.py -v`
Expected: import failure because the composer does not exist.

- [ ] **Step 3: Implement deterministic five-layer composition**

Create four strategy definitions B-E with prompt, palette, product placement, text alignment, badge, and decoration settings. Render all marketing text with a local font onto transparent RGBA layers. Fit the unchanged reference cutout without stretching. Composite a preview only after preserving every source layer separately.

- [ ] **Step 4: Run tests and verify GREEN**

Run: `pytest tests/test_compose.py -v`
Expected: all composition tests pass.

### Task 4: Subject Extraction And Provider Backgrounds

**Files:**
- Create: `src/stb_studio/subject.py`
- Create: `src/stb_studio/provider.py`
- Create: `tests/test_subject.py`
- Create: `tests/test_provider.py`

- [ ] **Step 1: Write failing subject and provider tests**

```python
def test_extract_subject_uses_existing_alpha_without_model(rgba_subject):
    result = extract_subject(rgba_subject)
    assert result.getchannel("A").getextrema() == (0, 255)


def test_provider_decodes_openai_compatible_b64_image(fake_session, provider_config):
    client = ImageProvider(provider_config, session=fake_session)
    result = client.generate_background("clean studio background", 1024, 1024)
    assert result.size == (1024, 1024)
```

- [ ] **Step 2: Run tests and verify RED**

Run: `pytest tests/test_subject.py tests/test_provider.py -v`
Expected: import failures for the missing modules.

- [ ] **Step 3: Implement subject extraction and paid-call boundary**

Use the existing alpha channel when present; otherwise call `rembg.remove()` and validate a non-empty mask. The provider posts only to `<base_url>/v1/images/generations`, uses the exact configured model ID, requests one square PNG, decodes `b64_json`, retries retryable timeouts twice, and returns a descriptive error without including credentials. Add a deterministic local-background provider used by tests and as an explicit `--offline` fallback.

- [ ] **Step 4: Run tests and verify GREEN**

Run: `pytest tests/test_subject.py tests/test_provider.py -v`
Expected: all extraction and provider tests pass with no network calls.

### Task 5: End-To-End CLI And Output Contract

**Files:**
- Create: `src/stb_studio/pipeline.py`
- Create: `src/stb_studio/cli.py`
- Create: `src/stb_studio/__main__.py`
- Create: `tests/test_pipeline.py`
- Modify: `README.md`

- [ ] **Step 1: Write failing pipeline test**

```python
def test_build_job_creates_baseline_and_four_layered_projects(tmp_path, reference_image, offline_provider):
    result = build_job(reference_image, output_dir=tmp_path, brief=brief(), provider=offline_provider)
    assert [variant.code for variant in result.variants] == ["A", "B", "C", "D", "E"]
    assert len(list(tmp_path.glob("*/**/*.invk"))) == 4
    assert (tmp_path / "contact-sheet.png").exists()
    assert validate_job_manifest(tmp_path / "job.json").variant_count == 5
```

- [ ] **Step 2: Run tests and verify RED**

Run: `pytest tests/test_pipeline.py -v`
Expected: import failure because the pipeline does not exist.

- [ ] **Step 3: Implement resumable job builder and CLI**

The CLI accepts `--reference`, `--output`, `--title`, `--subtitle`, `--badge`, `--model`, `--offline`, and `--force`. It writes baseline A, projects B-E, flattened previews, all transparent layer PNGs, prompts, metadata, `job.json`, and a contact sheet. Existing completed variants are reused unless `--force` is set.

- [ ] **Step 4: Run tests and verify GREEN**

Run: `pytest -q`
Expected: all tests pass and no paid network call occurs.

### Task 6: Codex Skill, MCP, And Real Canvas Verification

**Files:**
- Create: `codex-skill/SKILL.md`
- Create: `mcp/stb_invokeai_mcp.py`
- Create: `tests/test_mcp.py`
- Create: `scripts/install-local.sh`

- [ ] **Step 1: Write failing MCP contract tests**

```python
def test_mcp_lists_layered_workflow_tools():
    names = set(load_tool_names())
    assert {"stb_build_layered_cards", "stb_validate_invk", "stb_open_output"} <= names
```

- [ ] **Step 2: Run tests and verify RED**

Run: `pytest tests/test_mcp.py -v`
Expected: MCP module or required tools are missing.

- [ ] **Step 3: Implement skill, MCP wrappers, and installer**

Expose status, build, validate, and output-list operations without returning secrets. The Codex skill tells agents to use one reference, keep API keys outside Git, generate B-E independently, validate every `.invk`, and require designer review before marketplace use.

- [ ] **Step 4: Run automated verification**

Run: `pytest -q && python -m compileall -q src mcp && python -m stb_studio --help`
Expected: tests and compilation pass; CLI help lists the build command.

- [ ] **Step 5: Run a real local job**

Run the CLI against one existing InvokeAI reference image with the configured Provod provider. If the provider is unavailable, record the provider error and complete the output with `--offline` so the `.invk` and layering path are still verified.

- [ ] **Step 6: Load one produced `.invk` in InvokeAI Canvas**

Open `http://localhost:9090/app`, choose Canvas Project → Load, select a produced `.invk`, and verify five independently selectable raster layers, correct 1024x1536 framing, nonblank artwork, and no overlapping UI errors.

- [ ] **Step 7: Commit and update the draft PR**

Run: `git status --short`, stage only intended files, commit, push `codex/design-spec`, and update PR #1 with the real verification result.
