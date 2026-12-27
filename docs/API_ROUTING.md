# API setup and key safety

TrustBench calls every model through one account, [TokenEase](https://tokenease.ai), so there is only one key to protect. OpenRouter is also accepted as a setting, but the model ids in this repository are TokenEase ids, so they may need changing.

## Set up a key

1. Copy the example file:

   ```bash
   cp .env.example .env
   ```

2. In `.env`, fill in `TOKENEASE_API_KEY` and `TRUSTBENCH_ROUTER_BASE_URL`. The base URL is in your TokenEase dashboard. TrustBench adds `/chat/completions` to it.

3. Load the file into your terminal session. TrustBench reads environment variables and doesn't open `.env` itself.

   ```bash
   set -a; source .env; set +a
   ```

4. Run a real comparison. This uses paid credits.

   ```bash
   trustbench compare "Your prompt" --models openai/gpt-6.3-astra --mode api
   ```

`trustbench run --mode api` isn't connected yet and stops with an error.

## Key safety

- **The key stays in the environment.** It is only sent in the request to the API. It isn't printed in errors, logs or reports.
- **`.env` is ignored by git.** Only `.env.example`, with blank values, is in the repository.
- **No key means no run.** API mode stops with an error instead of using simulated replies, which could be mistaken for real results.
- **Set a spending limit** on the key if the provider allows it.
- **If a key leaks, revoke it first.** Deleting the commit isn't enough, because anything pushed may already have been copied.
