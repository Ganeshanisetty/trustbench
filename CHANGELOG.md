# Changelog

## Unreleased

### Added
- Prompt comparison: `trustbench compare` sends one prompt to the selected models and compares the answers, speed, cost and flags.
- Real API calls for prompt comparison, through TokenEase.
- Automated tests on GitHub Actions.

### Changed
- The model list now has the 14 text models offered by TokenEase, with prices checked on 24 December 2026.
- `trustbench run` shows a short error for an unknown model or a missing file.

## 0.1.0 (23 December 2026)

### Added
- Test suite runner with simulated mode, scoring and a Markdown report.
- 14 sample support tickets, including hard cases such as a hacked account described calmly.
- Tests for scoring, the model list and the runner.
