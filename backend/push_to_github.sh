#!/usr/bin/env bash
# Usage:  ./push_to_github.sh https://github.com/<org>/<repo>.git
# Run from the unzipped backend/ folder. Copies it into <repo>/backend/, scans for secrets, commits, pushes.
set -euo pipefail
REPO_URL="${1:?give the GitHub repo URL}"
SRC="$(pwd)"
WORK="$(mktemp -d)"
git clone "$REPO_URL" "$WORK/repo"
mkdir -p "$WORK/repo/backend"
cp -r "$SRC"/. "$WORK/repo/backend/"
find "$WORK/repo/backend" \( -name '__pycache__' -o -name '.pytest_cache' -o -name '.ipynb_checkpoints' \) -prune -exec rm -rf {} +
cd "$WORK/repo"
# GitHub only runs workflows from the repo ROOT: move .github out of backend/
if [ -d backend/.github ]; then mkdir -p .github && cp -r backend/.github/. .github/ && rm -rf backend/.github; fi
if grep -rEn "AIza[0-9A-Za-z_-]{20,}|sk-[A-Za-z0-9]{20,}|LLM_API_KEY *= *['\"][^'\"]{10,}" backend; then
  echo "ABORT: possible API key found above. Remove it first."; exit 1
fi
git add backend .github 2>/dev/null || git add backend
git commit -m "Backend: FastAPI + Gemini suggestions, verifier, tests (prompt frozen)" || echo "nothing to commit"
git push
echo "Pushed. Repo checked out at $WORK/repo"
