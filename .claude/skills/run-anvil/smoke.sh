#!/usr/bin/env bash
# Smoke-test the anvil CLI: run representative commands, check exit codes and output.
# Run from the repository root:  bash .claude/skills/run-anvil/smoke.sh
# Update the expectations below when commands or built-in packs change.
set -uo pipefail

# Typer forces ANSI output when GITHUB_ACTIONS is set; this turns it off.
export _TYPER_FORCE_DISABLE_TERMINAL=1

fail=0

# check <expected-exit> <expected-output-substring> <anvil args...>
check() {
  local want_code=$1 want_text=$2
  shift 2
  local out code
  out=$(uv run --locked anvil "$@" 2>&1)
  code=$?
  if [[ $code -eq $want_code && $out == *"$want_text"* ]]; then
    echo "PASS  anvil $*  (exit $code)"
  else
    echo "FAIL  anvil $*  (exit $code, want $want_code; want output containing '$want_text')"
    echo "$out" | sed 's/^/      /'
    fail=1
  fi
}

check 0 "anvil $(uv version --short)" version
check 0 "anvil $(uv version --short)" -v version
check 0 "Commands"                  --help
check 2 "Usage: anvil"              # no args: help, exit 2
check 2 "No such command 'bogus'"   bogus
out_dir=$(mktemp -d)
trap 'rm -rf "$out_dir"' EXIT
check 0 "framework: fastapi"        list
check 0 "Forged 22 files"           new demo --kind rest-api --framework fastapi --db mongodb --orm beanie --output "$out_dir"
check 1 "use --force"               new demo --output "$out_dir"
check 0 "Forged"                    new demo --output "$out_dir" --force
check 0 "==> AGENTS.md"             new other --dry-run --output "$out_dir"
check 1 "orm/beanie requires one of: datastore/mongodb" new bad --orm beanie --output "$out_dir"
check 2 "Missing argument 'name'"   new

# check / sync round trip on the forged project
proj="$out_dir/demo"
check 0 "context is up to date"     check "$proj"
echo "my edits" > "$proj/CLAUDE.md"
check 1 "modified: CLAUDE.md"       check "$proj"
check 1 "edited by hand: CLAUDE.md" sync "$proj"
check 0 "write: CLAUDE.md"          sync "$proj" --force
check 0 "context is up to date"     check "$proj"

# init on an existing repository
repo="$out_dir/repo"
mkdir -p "$repo"
printf '[project]\nname = "shop"\ndependencies = ["flask", "pymysql", "sqlalchemy"]\n' > "$repo/pyproject.toml"
touch "$repo/poetry.lock"
check 0 "framework/flask: dependency flask" init "$repo"
check 0 "context is up to date"     check "$repo"
check 1 "already exist"             init "$repo"
mkdir -p "$out_dir/empty"
check 1 "pyproject.toml not found"  init "$out_dir/empty"

if [[ $fail -eq 0 ]]; then echo "smoke: all passed"; else echo "smoke: FAILED"; fi
exit $fail
