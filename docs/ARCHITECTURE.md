# Architecture

TrustBench is a small Python package that uses only the standard library.

## Modules

| Module | Job |
| --- | --- |
| `models.py` | The list of 14 models, with their ids, prices and simulated-mode settings |
| `cases.py` | Loads and checks test cases from JSON |
| `runner.py` | Sends every test case to every selected model |
| `scoring.py` | Works out accuracy, macro F1, urgent recall, invented facts and latency |
| `compare.py` | Sends one prompt to the selected models and compares the answers |
| `router.py` | Reads the API key from the environment and makes the API calls |
| `report.py` | Writes the ranking and failures as Markdown |
| `__main__.py` | The command line |

## Flow

```mermaid
flowchart TD
    A[cases.py] --> B[runner.py]
    M[models.py] --> B
    M --> C[compare.py]
    B -->|simulated| D[scoring.py]
    C -->|simulated or real| D
    C -->|real API calls| R[router.py]
    D --> E[report.py]
```

`runner.py` also has an API mode, but `router.py` doesn't support test cases yet, so it stops with an error.

## Design choices

- **Every model sees the same input.** Otherwise the comparison wouldn't be fair.
- **Failures are listed, not only counted.** Reading the wrong replies shows whether a mistake is serious.
- **Simulated replies are repeatable.** The same model and input always give the same sample reply, which keeps the tests stable.
- **Simulated results are labelled in the data itself,** with `"simulated": true`, as well as in the output.
- **API mode never falls back to simulated replies.** It stops with an error if the key is missing.
