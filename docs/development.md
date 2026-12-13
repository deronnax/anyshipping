# Development and tests

```bash
uv sync --all-extras
uv run ruff check . && uv run ruff format --check . && uv run mypy --strict src
uv run pytest                                  # offline: only loopback sockets allowed
uv run pytest --cov && uv run python scripts/coverage_gates.py
uv run pytest --conformance-raw=reports/raw.json && \
  uv run python scripts/conformance_report.py reports/raw.json --json reports/c.json --markdown reports/c.md
uv build && uvx twine check dist/*
```

How the test suite is set up:
- **Network guard:** `pytest-socket` permits only loopback connections, which asyncio needs for its
  event-loop socket pair. Every other host is blocked, and `tests/unit/test_network_guard.py` proves it.
- **Markers:** `unit`, `contract`, `provider`, `integration`, `sandbox`, `django`.
- **Sandbox tests** are excluded by default and are not part of CI. EasyPost test-mode validation needs
  explicit opt-in and a test key: see
  [EasyPost sandbox validation](providers/easypost.md#sandbox-validation-opt-in-test-mode-only).
- **Fixtures** are synthetic, documented-shape JSON in `tests/fixtures/`, with no real persons or traffic.
- **CI** (`.github/workflows/ci.yml`) covers:
  - ruff and mypy;
  - core tests on Python 3.12–3.15 without extras;
  - one job per extra;
  - Django 5.2, 6.0 and 6.1;
  - macOS and Windows;
  - lowest-direct and highest dependency resolution;
  - wheel and sdist build, then install-and-smoke outside the checkout;
  - `pip-audit`;
  - coverage gates and the conformance report;
  - the documentation build.

## Documentation

The documentation is built with Sphinx and MyST (Markdown) and published on Read the Docs from
`.readthedocs.yaml`. To build it locally, with warnings as errors as in CI:

```bash
uv sync --all-extras --group docs
uv run sphinx-build -W --keep-going -b html docs docs/_build/html
```

The README quickstart is included in [Quickstart](quickstart.md) and executed by
`tests/unit/test_readme.py`. The webhook view in [Tracking webhooks](webhooks.md) is executed by
`tests/unit/test_django.py`.
