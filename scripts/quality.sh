#!/usr/bin/env bash
# Gate de qualidade do repo: testes Node (templates e hook pre-push), ruff (complexidade ≤ 15)
# e pytest nos scripts Python do plugin. É o mesmo comando no CI (.github/workflows/ci.yml)
# e na máquina local. Precisa de node e do uv (https://docs.astral.sh/uv/).
set -euo pipefail
cd "$(dirname "$0")/.."

py() {
  uv run --quiet --python 3.12 --no-project --with-requirements requirements-dev.txt "$@"
}

echo "▸ node --test"
node --test
echo "▸ ruff check"
py ruff check .
echo "▸ pytest"
py pytest
echo "✓ quality verde"
