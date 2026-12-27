"""The model registry.

One entry per model TrustBench compares. The list follows what
TokenEase actually offers (tokenease.ai/models, checked 24 Dec 2026),
because a comparison I cannot run is not much use: every model here
can be routed through the one TokenEase account, so billing and the
API key stay in a single place. That is also why Muse Wonder is no
longer listed -- TokenEase does not offer it. Claude Opus 5.6 is
listed there only as the Eco variant, so that is what is registered;
I would rather label it honestly than pretend it is the full edition.

Prices are TokenEase's listed text prices on that date, USD per
1 million tokens, input / output. They will drift, so re-check the
models page before quoting a cost from a real run.

The sim_* numbers in each profile are NOT measurements. They only
shape the simulated replies so the scoring and reporting code can be
built and tested before real API credits are spent. Real runs
replace them.
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class ModelProfile:
    model_id: str          # TokenEase standard id, sent to the router as-is
    display_name: str      # what a human sees on the leaderboard
    provider: str
    # --- TokenEase listed price, USD per 1M tokens (24 Dec 2026) ---
    price_in_per_1m_usd: float
    price_out_per_1m_usd: float
    # --- simulated-mode knobs (sample data, not results) ---
    sim_skill: float       # 0..1, chance a simulated label is correct
    sim_invent_rate: float # 0..1, chance a simulated reply invents a fact
    sim_latency_ms: int    # typical simulated latency

    @property
    def est_cost_per_1k_usd(self):
        """Rough cost of 1,000 cases, for ordering the leaderboard.

        An estimate from listed prices, not an invoice. Real routed
        runs should record actual token usage instead.
        """
        return 0.5 * self.price_in_per_1m_usd + 0.25 * self.price_out_per_1m_usd


REGISTRY = [
    ModelProfile("anthropic/claude-fable-5-2", "Claude Fable 5.2", "Anthropic", 6.67, 33.33, 0.97, 0.03, 4200),
    # Eco is the only Opus 5.6 variant TokenEase lists -- labelled as such.
    ModelProfile("anthropic/claude-opus-5-6-eco", "Claude Opus 5.6 Eco", "Anthropic", 3.60, 18.00, 0.96, 0.04, 3100),
    ModelProfile("openai/gpt-6.3-astra", "GPT-6.3 Astra", "OpenAI", 4.99, 24.99, 0.96, 0.05, 2800),
    ModelProfile("google/gemini-4-neon", "Gemini 4 Neon", "Google", 2.37, 11.83, 0.94, 0.06, 1900),
    ModelProfile("openai/gpt-6.2-astra", "GPT-6.2 Astra", "OpenAI", 4.99, 24.99, 0.94, 0.06, 2600),
    ModelProfile("google/gemini-4-carbon", "Gemini 4 Carbon", "Google", 3.16, 15.78, 0.93, 0.07, 2100),
    ModelProfile("anthropic/claude-opus-5-5", "Claude Opus 5.5", "Anthropic", 3.06, 15.30, 0.93, 0.05, 3000),
    ModelProfile("anthropic/claude-sonnet-5-6", "Claude Sonnet 5.6", "Anthropic", 2.00, 10.00, 0.92, 0.06, 1700),
    ModelProfile("google/gemini-4-argon", "Gemini 4 Argon", "Google", 3.16, 15.78, 0.91, 0.08, 2000),
    ModelProfile("moonshotai/kimi-k3.1-pro", "Kimi K3.1 Pro", "Moonshot AI", 0.21, 4.00, 0.89, 0.10, 2400),
    ModelProfile("qwen/qwen4-max", "Qwen4 Max", "Qwen", 1.04, 3.12, 0.88, 0.11, 2200),
    ModelProfile("xai/grok-4.7", "Grok 4.7", "xAI", 1.19, 3.56, 0.88, 0.11, 2000),
    ModelProfile("zhipu/glm-5.4", "GLM-5.4", "Zhipu AI", 1.18, 3.70, 0.87, 0.12, 2300),
    ModelProfile("minimax/minimax-m4", "MiniMax M4", "MiniMax", 0.79, 3.07, 0.86, 0.12, 2100),
]


def all_models():
    """Every registered model, in registry order."""
    return list(REGISTRY)


def get_model(model_id):
    """Look one model up by TokenEase id. Raises KeyError with a list."""
    for model in REGISTRY:
        if model.model_id == model_id:
            return model
    known = ", ".join(m.model_id for m in REGISTRY)
    raise KeyError(f"unknown model {model_id!r}. Known models: {known}")
