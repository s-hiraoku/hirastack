#!/usr/bin/env bash
# Run the behavioral skill evals with claude plugin eval. Real model runs, billed to you.
# Usage: evals/run.sh [skill ...] [-- more claude plugin eval options]
#   evals/run.sh                          every case, 3 runs each, with and without the plugin
#   evals/run.sh verify-design            one skill's cases
#   evals/run.sh -- --runs 1 --max-cost-usd 5
set -eu
cd "$(dirname "$0")/.."

if ! python3 -m hirastack skills --root . --evals evals > /dev/null; then
  python3 -m hirastack skills --root . --evals evals
  exit 1
fi

tags=()
while [ $# -gt 0 ] && [ "$1" != "--" ]; do
  case "$1" in */* | .* | -*) skill_ok=no ;; *) skill_ok=yes ;; esac
  if [ "$skill_ok" = no ] || [ ! -d "skills/$1" ] || [ ! -d "evals/$1" ]; then
    echo "no eval cases for skill: $1 (see evals/)" >&2
    exit 2
  fi
  tags+=(--tag "$1")
  shift
done
[ $# -gt 0 ] && shift

exec claude plugin eval . --scaffold --allow-tools Bash Write Edit --trust-plugin --no-publish ${tags[@]+"${tags[@]}"} "$@"
