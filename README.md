# Evidence for ranxi2001/sub2api#1135

Workflow `.github/workflows/pr1135-ccswitch-evidence.yml`:

1. Build the CC Switch import link with sub2api's own `buildCcSwitchImportDeeplink` at the PR base (`7b14ecbde`) and head (`4f009e828`).
2. Import each link with CC Switch `64c9fb4`'s `import_provider_from_deeplink`, then `ProviderService::switch` (direct mode), in an isolated test HOME, for three prior Codex login states (API-key login, ChatGPT login, no credentials) and login preservation off/on. Copy the live `~/.codex/config.toml` / `auth.json` it wrote.
3. Start `codex app-server` (npm `@openai/codex@0.172.0`) on each live config, call `model/list`, and record the catalog request a local mock received.

Fictional keys only. Raw outputs are in the run's `pr1135-ccswitch-evidence` artifact.
