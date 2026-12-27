# Models

TrustBench compares 14 text models, all called through one TokenEase account. The model ids and prices below were checked on 24 December 2026. Prices change, so check them again before a paid run.

Prices are in US dollars per 1 million tokens.

| Model | Provider | TokenEase model id | Input | Output |
| --- | --- | --- | ---: | ---: |
| Claude Fable 5.2 | Anthropic | `anthropic/claude-fable-5-2` | 6.67 | 33.33 |
| Claude Opus 5.6 Eco | Anthropic | `anthropic/claude-opus-5-6-eco` | 3.60 | 18.00 |
| GPT-6.3 Astra | OpenAI | `openai/gpt-6.3-astra` | 4.99 | 24.99 |
| Gemini 4 Neon | Google | `google/gemini-4-neon` | 2.37 | 11.83 |
| GPT-6.2 Astra | OpenAI | `openai/gpt-6.2-astra` | 4.99 | 24.99 |
| Gemini 4 Carbon | Google | `google/gemini-4-carbon` | 3.16 | 15.78 |
| Claude Opus 5.5 | Anthropic | `anthropic/claude-opus-5-5` | 3.06 | 15.30 |
| Claude Sonnet 5.6 | Anthropic | `anthropic/claude-sonnet-5-6` | 2.00 | 10.00 |
| Gemini 4 Argon | Google | `google/gemini-4-argon` | 3.16 | 15.78 |
| Kimi K3.1 Pro | Moonshot AI | `moonshotai/kimi-k3.1-pro` | 0.21 | 4.00 |
| Qwen4 Max | Qwen | `qwen/qwen4-max` | 1.04 | 3.12 |
| Grok 4.7 | xAI | `xai/grok-4.7` | 1.19 | 3.56 |
| GLM-5.4 | Zhipu AI | `zhipu/glm-5.4` | 1.18 | 3.70 |
| MiniMax M4 | MiniMax | `minimax/minimax-m4` | 0.79 | 3.07 |

TokenEase lists Claude Opus 5.6 only as the Eco variant, so that is the one used here.

The estimated cost per 1,000 test cases assumes about 500 input tokens and 250 output tokens per case.

## Add a model

Add one `ModelProfile` entry to `src/trustbench/models.py` with its TokenEase id and prices. The runner, scoring and report pick it up automatically. The `sim_*` values only shape the simulated replies. They aren't measurements.
