# Provod API

## Endpoints And Authentication

- REST API root: `https://api.provod.ai/v1`
- InvokeAI OpenAI-provider base URL: `https://api.provod.ai`
- Authentication: bearer API key stored only in local secret configuration or an environment variable.
- Local InvokeAI secret target: `/home/codex/workspace/invokeai/api_keys.yaml`

Never print, echo, inspect in chat, or commit a key. Do not ask the operator to paste a key into a public issue or repository. Report only `api_key_configured: true|false`.

If the transferred skill contains `private/api_keys.yaml`, copy it to the target with mode `600` without displaying its contents. Back up an existing target before replacing it. The public skill archive and public GitHub repository never contain this file.

If the private file is absent, configure the key through InvokeAI's External Providers UI or set `STB_API_KEY` only in the local process environment. Keep `config/config.example.yaml` as a placeholder-only application configuration.

## Model Policy

Call authenticated `GET https://api.provod.ai/v1/models` before changing the catalog. Keep only exact IDs returned by that endpoint. The tracked catalog currently contains:

- `openai/gpt-image-2`: default production image model; reference-image modes enabled.
- `google/gemini-3-pro-image`: Nano Banana Pro; background generation only until edit support is verified.
- `google/gemini-3.1-flash-image`: Nano Banana 2; background generation only until edit support is verified.
- `google/gemini-3.1-flash-lite-image`: Nano Banana Lite; background generation only until edit support is verified.

Use `openai/gpt-image-2` only when the exact ID is present. Do not strip provider prefixes.

## Safe Checks

Use the repository's safe model/API checks before a paid run. Structural tests use `--offline`. A real image generation requires explicit user intent.

Handle failures once:

- `401/403`: stop and report authentication or access failure.
- `Image pricing is not configured`: provider/account configuration is missing; do not retry.
- Insufficient balance: stop and report that funding is required.
- Timeout: inspect service status and logs; do not blindly repeat a potentially billable call.
- Model unavailable: refresh `/v1/models` and use only an exact returned ID.
