"""Server-side API router (TokenEase / OpenRouter).

One router account instead of a key per provider. The key is read
from the environment on the server and nowhere else: not from a file
in the repo, not from the browser, not from a command-line argument
(which would end up in shell history and process listings).

call_prompt (used by prompt comparison) makes the real request once a
key and TRUSTBENCH_ROUTER_BASE_URL are set. call_model (used by the
labelled test cases) isn't connected yet, and says so with an error.
"""

import json
import os
import time
import urllib.error
import urllib.request

SUPPORTED = {
    "tokenease": "TOKENEASE_API_KEY",
    "openrouter": "OPENROUTER_API_KEY",
}


class RouterError(RuntimeError):
    pass


class RouterNotWired(RouterError):
    pass


def router_config(env=None):
    """Work out which router to use and whether a key is present."""
    env = os.environ if env is None else env
    name = (env.get("TRUSTBENCH_ROUTER") or "tokenease").strip().lower()
    if name not in SUPPORTED:
        raise RouterError(
            f"TRUSTBENCH_ROUTER={name!r} is not supported. "
            f"Use one of: {', '.join(sorted(SUPPORTED))}"
        )
    key = (env.get(SUPPORTED[name]) or "").strip()
    return name, key


def require_key(env=None):
    """Return (router_name, key) or raise. Never falls back silently."""
    name, key = router_config(env)
    if not key:
        raise RouterError(
            f"No {SUPPORTED[name]} in the environment, so API mode cannot run. "
            "Set it as described in docs/API_ROUTING.md, "
            "or use --mode simulated for sample data."
        )
    return name, key


def call_model(model, case, env=None):
    """Send one case to one model through the router.

    For now this raises RouterNotWired after the key check, so an
    API-mode run can never quietly produce simulated numbers.
    """
    name, _key = require_key(env)
    raise RouterNotWired(
        f"The {name} key was found, but test-case runs are not connected to "
        "the API yet. Use --mode simulated for labelled sample data, or the "
        "compare command for real calls."
    )


def call_prompt(model, prompt, env=None):
    """Send one user prompt to one selected model through the router.

    Prompt comparison calls this once per selected model with exactly
    the same prompt, so the answers are comparable. Returns the answer,
    the latency in milliseconds and the token usage.

    Without a key and base URL it raises an error instead of returning
    simulated answers that look real.
    """
    env = os.environ if env is None else env
    name, key = require_key(env)
    base = (env.get("TRUSTBENCH_ROUTER_BASE_URL") or "").strip().rstrip("/")
    if not base:
        raise RouterNotWired(
            f"The {name} key check passed, but no "
            "TRUSTBENCH_ROUTER_BASE_URL is configured server-side, so "
            "the prompt cannot be sent yet. Set it from the router "
            "dashboard, or use simulated mode (labelled sample data)."
        )

    body = json.dumps({
        "model": model.model_id,
        "messages": [{"role": "user", "content": prompt}],
    }).encode()
    request = urllib.request.Request(
        f"{base}/chat/completions",
        data=body,
        headers={
            "Authorization": f"Bearer {key}",
            "Content-Type": "application/json",
        },
        method="POST",
    )
    started = time.monotonic()
    try:
        with urllib.request.urlopen(request, timeout=120) as response:
            payload = json.loads(response.read().decode())
    except urllib.error.HTTPError as exc:
        raise RouterError(
            f"{name} router returned HTTP {exc.code} for "
            f"{model.model_id}. Check the model id, credits and key "
            "scope; the key itself is never printed here."
        ) from None
    except (urllib.error.URLError, TimeoutError) as exc:
        raise RouterError(
            f"Could not reach the {name} router for {model.model_id}: "
            f"{exc.__class__.__name__}."
        ) from None
    latency_ms = int((time.monotonic() - started) * 1000)

    try:
        answer = payload["choices"][0]["message"]["content"]
    except (KeyError, IndexError, TypeError):
        raise RouterError(
            f"Unexpected {name} router response shape for "
            f"{model.model_id}; no answer text found."
        ) from None
    usage = payload.get("usage") or {}
    return answer, latency_ms, {
        "tokens_in": usage.get("prompt_tokens"),
        "tokens_out": usage.get("completion_tokens"),
    }
