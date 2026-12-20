#!/usr/bin/env bash
# Vérifie les licences des dépendances livrées (sans les outils de développement).
# Politique et exceptions : docs/licences.md.
set -euo pipefail
cd "$(dirname "$0")/.."

ALLOWED="MIT;MIT License;BSD;BSD License;BSD-2-Clause;BSD-3-Clause;0BSD;Apache-2.0;Apache Software License;ISC;ISC License (ISCL);Python Software Foundation License;PSF-2.0;MPL-2.0;Mozilla Public License 2.0 (MPL 2.0);CC0-1.0;BlueOak-1.0.0"
# Exceptions documentées (LGPL en liaison dynamique) : voir docs/licences.md.
PY_EXCEPTIONS="psycopg psycopg-binary"

echo "== Python (dépendances de production) =="
venv="$(mktemp -d)/venv"
UV_PROJECT_ENVIRONMENT="$venv" uv sync --frozen --no-dev --quiet
uv pip install --quiet --python "$venv/bin/python" pip-licenses
# pip-licenses et ses propres dépendances ne sont pas livrés avec Jalonia.
tool_pkgs="pip-licenses prettytable wcwidth"
# shellcheck disable=SC2086
"$venv/bin/pip-licenses" --from=mixed --format=plain --ignore-packages $tool_pkgs $PY_EXCEPTIONS \
  --partial-match --allow-only="$ALLOWED"
echo "Exceptions Python documentées : $PY_EXCEPTIONS"

echo "== npm (dépendances de production) =="
(cd frontend && [ -d node_modules ] || npm ci --silent)
(cd frontend && npx --yes license-checker-rseidelsohn@4 --production --excludePrivatePackages --summary --onlyAllow "$ALLOWED")
