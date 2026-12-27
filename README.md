<p align="center">
  <img src="assets/trustbench-logo.png" alt="TrustBench, AI agent evaluation platform" width="520">
</p>

# TrustBench

[![Tests](https://github.com/Ganeshanisetty/trustbench/actions/workflows/tests.yml/badge.svg)](https://github.com/Ganeshanisetty/trustbench/actions/workflows/tests.yml)

A tool for testing AI models before putting them in front of users. It sends the same prompt or test cases to several models, then compares their accuracy, invented facts, speed and cost.

**Author:** Ganesh Anisetty

I'm building it on my own. The idea came from two earlier projects: [my MSc dissertation](https://github.com/Ganeshanisetty/chatbot-satisfaction-prediction), which compared five models on 26,872 support messages, and [my email support system](https://github.com/Ganeshanisetty/email-support-agents), where I needed a repeatable way to check whether an AI agent was safe to use.

## What works today

| Feature | Simulated mode | Real API |
| --- | --- | --- |
| **Compare one prompt** across the models you choose | Yes | Yes |
| **Run the test suite** of 14 labelled support tickets | Yes | Not yet |

Simulated mode uses made-up sample replies, so the tool can be tried without an API key. Those results are always labelled as simulated, and they say nothing about how good the real models are.

## How it works

```mermaid
flowchart LR
    A[Prompt or test cases] --> B{Mode}
    B -->|simulated| C[Sample replies]
    B -->|api| D[TokenEase API]
    C --> E[Scoring]
    D --> E
    E --> F[Ranking]
    E --> G[Failures and flags]
```

1. **Same input for every model:** each selected model gets exactly the same prompt or test case.
2. **Checks on every answer:** TrustBench looks for invented contact details, forbidden claims, refusals and answers that miss the point.
3. **Scores:** the test suite reports accuracy, macro F1, how many urgent tickets were caught, how often facts were invented, speed and estimated cost.
4. **Failures listed in full:** the report shows each wrong reply next to its ticket, because an average score can hide a serious mistake.

## First real comparisons

On 24 December 2026 I ran two prompts through the TokenEase API, with four models each.

| Prompt | Models | What happened |
| --- | --- | --- |
| Write a resume summary for someone with Python and SQL but no cloud experience | Claude Fable 5.2, GPT-6.3 Astra, Gemini 4 Neon, Kimi K3.1 Pro | No model invented cloud skills. Claude Fable 5.2 gave the best answer. |
| Handle a support ticket about a hacked account | Claude Fable 5.2, GPT-6.3 Astra, Gemini 4 Neon, Claude Sonnet 5.6 | All four treated it as critical, and none promised a refund or a fixed time. Claude Sonnet 5.6 came first, with the fastest reply (5.1 seconds). GPT-6.3 Astra used the fewest tokens (145). |

These were single runs, and the full answers aren't saved in this repository. They're a first check, not a ranking of the models.

## Run it

You need Python 3.11 or newer. TrustBench has no other dependencies.

```bash
git clone https://github.com/Ganeshanisetty/trustbench.git
cd trustbench
pip install -e .
```

**Run the test suite** on sample replies and save a report:

```bash
trustbench run --report report.md
```

**Compare one prompt** across three models:

```bash
trustbench compare "Write a resume summary for Priya: Python and SQL, no cloud experience" \
  --models anthropic/claude-fable-5-2,openai/gpt-6.3-astra,google/gemini-4-neon
```

Both commands use simulated mode unless you add `--mode api`. For real answers, set up a key as described in [API setup and key safety](docs/API_ROUTING.md), then add `--mode api` to the `compare` command.

**Run the tests:**

```bash
pip install pytest
pytest
```

## Limitations and next steps

- **The test suite isn't connected to the API yet.** Only prompt comparison makes real calls. Connecting the suite is the next step.
- **The check for invented facts is simple.** It looks for set phrases and new contact details, so it misses subtler inventions. It can also flag a correct sentence such as "no AWS experience". I plan to add a second model as a judge, checked against human ratings.
- **The prompt comparison score is a rough guide.** It rewards answers that reuse words from the prompt, so it's worth reading the answers too.
- **The test suite is small.** I wrote the 14 tickets and their labels myself. They catch obvious failures but can't rank models in general.
- **Suite costs are estimates.** They use listed prices and an assumed number of tokens.

## What's in this repository

| Path | Contents |
| --- | --- |
| `src/trustbench/` | The models list, runner, scoring, prompt comparison, API calls and report |
| `examples/` | The 14 sample support tickets |
| `tests/` | Automated tests, which don't need an API key |
| `docs/` | [Architecture](docs/ARCHITECTURE.md), [models and prices](docs/MODELS.md), and [API setup and key safety](docs/API_ROUTING.md) |

## License

[MIT](LICENSE)

**Tools:** Python, pytest, GitHub Actions
