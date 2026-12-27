#!/usr/bin/env bash
# next-goal on-demand candidate-pool regression (#517).
#
# A failed backlog lookup must never look like an empty backlog. The collector
# supplies data only, and invoking the skill must no longer prefetch it.
# Deterministic: gh is stubbed on PATH, so no real backlog is consulted.

set -uo pipefail

root="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"   # thinking-tools/
script="${root}/scripts/next-candidate.py"

pass=0
fail=0
tmp="$(mktemp -d)"
trap 'rm -rf "$tmp"' EXIT

ok()   { pass=$((pass + 1)); }
bad()  { fail=$((fail + 1)); printf 'FAIL: %s\n' "$1" >&2; }
check(){ if [ "$2" = "$3" ]; then ok; else bad "$1 — expected [$3], got [$2]"; fi; }

command -v jq >/dev/null 2>&1 || { echo "SKIP: jq not installed" >&2; exit 0; }
command -v python3 >/dev/null 2>&1 || { echo "SKIP: python3 not installed" >&2; exit 0; }

# --- fixture repos -----------------------------------------------------------------
mk_repo() {  # $1 = dir, $2 = remote url (empty for none)
  mkdir -p "$1" && git -C "$1" init -q 2>/dev/null
  git -C "$1" config user.email t@t && git -C "$1" config user.name t
  echo x > "$1/f.txt" && git -C "$1" add -A && git -C "$1" commit -qm "init"
  [ -n "$2" ] && git -C "$1" remote add origin "$2"
  return 0
}
mk_repo "$tmp/plain" ""
mk_repo "$tmp/gh" "https://github.com/example/example.git"

# --- hermetic "gh absent" PATH ------------------------------------------------------
# Never assume gh is missing from /usr/bin or /bin — GitHub Actions ubuntu runners ship
# gh preinstalled there, which is exactly what made "gh missing -> 조회 못 함" fail
# deterministically in CI while always passing on a local macOS/Homebrew PATH (#535).
# Build a PATH containing only symlinks to what this one invocation actually needs
# (python3 to run the script, git for its `git remote -v` check), with no gh in it.
no_gh_dir="$tmp/bin-no-gh"
mkdir -p "$no_gh_dir"
ln -s "$(command -v python3)" "$no_gh_dir/python3"
ln -s "$(command -v git)" "$no_gh_dir/git"

# --- gh stubs ----------------------------------------------------------------------
stub_dir="$tmp/bin"
mkdir -p "$stub_dir"
make_stub() {  # $1 = body
  printf '#!/usr/bin/env bash\n%s\n' "$1" > "$stub_dir/gh"
  chmod +x "$stub_dir/gh"
}

# === 1. no automatic Skill prefetch ================================================
check "retired hook file is absent" "$([ -e "$root/hooks/next-goal-context.sh" ] && echo present || echo absent)" "absent"
check "no candidate collector is registered as a hook" "$(jq -r '[.hooks[][] | .hooks[] | select(.command | test("next-goal-context|next-candidate"))] | length' "$root/.claude-plugin/plugin.json")" "0"

# === 2. local-only collection never fetches the backlog =============================
make_stub "echo called >> '$tmp/gh-calls'; echo '[]'"
out="$(env PATH="$stub_dir:$PATH" python3 "$script" --cwd "$tmp/gh" --local-only 2>/dev/null)"
check "local-only collection does not call gh" "$([ -e "$tmp/gh-calls" ] && echo called || echo none)" "none"
check "local-only collection reports an unqueried backlog" "$(printf '%s' "$out" | grep -c '조회 안 함')" "1"
check "local-only collection has chain depth" "$(printf '%s' "$out" | grep -c '체인 깊이')" "1"

# === 3. backlog failure is never an empty backlog ==================================
# A repo with no GitHub remote: reported as not-consulted, not as zero issues.
got="$(python3 "$script" --cwd "$tmp/plain" 2>/dev/null | grep -c '조회 안 함')"
check "no remote -> '조회 안 함'" "$got" "1"

# gh absent, GitHub remote present: reported as could-not-look.
got="$(env PATH="$no_gh_dir" python3 "$script" --cwd "$tmp/gh" 2>/dev/null | grep -c '조회 못 함')"
check "gh missing -> '조회 못 함'" "$got" "1"

# gh present but failing (auth expired / no access): reported as failed, not empty.
make_stub 'exit 1'
got="$(env PATH="$stub_dir:$PATH" python3 "$script" --cwd "$tmp/gh" 2>/dev/null | grep -c '조회 실패')"
check "gh failing -> '조회 실패'" "$got" "1"

# gh present and succeeding with zero issues: the ONLY case allowed to read as empty.
make_stub 'echo "[]"'
out="$(env PATH="$stub_dir:$PATH" python3 "$script" --cwd "$tmp/gh" 2>/dev/null)"
check "genuinely empty -> '실제로 비어'" "$(printf '%s' "$out" | grep -c '실제로 비어')" "1"
check "genuinely empty is not a failure line" "$(printf '%s' "$out" | grep -c '조회')" "0"

# === 4. collector carries data, not verdicts =========================================
# The impact floor / re-pick / disclose-your-pool rules belong to SKILL.md alone; shipping
# them in the payload too is duplication across the boundary (claude-kit-boundary altitude).
make_stub 'echo "[]"'
ctx="$(env PATH="$stub_dir:$PATH" python3 "$script" --cwd "$tmp/gh" 2>/dev/null)"
for verdict in '임팩트 바닥' '다시 고르세요' '밝히세요' '반드시 비교'; do
  check "payload omits verdict [$verdict]" "$(printf '%s' "$ctx" | grep -c "$verdict")" "0"
done

# === 5. gh-open-issues cache is written, never read (#528 cache, #638 fix) =========
# Test 3's "genuinely empty" call above already populated $tmp/gh's shared cache
# (.claude-kit/cache/gh-open-issues.json) with a successful EMPTY-backlog fetch, and it
# is seconds old — fresh by any TTL. That empty cache is the #638 shape exactly: retro's
# dedup writes it, retro/session-close then create issues, and this script runs last. So
# a fresh cache must NOT be served; the live fetch must win, or the issues the previous
# two steps just judged worth keeping vanish from the pool that picks the next goal.
# retro's dedup step (feedback-loop/skills/retro/SKILL.md) still reads the same cache via
# feedback-loop/scripts/gh-issues-cache.sh — this assertion is about the READER here only.
make_stub 'echo "[{\"number\":999,\"title\":\"just filed\",\"body\":\"\",\"labels\":[],\"updatedAt\":\"2026-08-15T00:00:00Z\"}]"'
out="$(env PATH="$stub_dir:$PATH" python3 "$script" --cwd "$tmp/gh" 2>/dev/null)"
check "a fresh cache does not hide a newly created issue" "$(printf '%s' "$out" | grep -c '#999')" "1"
check "the stale empty cache is not served" "$(printf '%s' "$out" | grep -c '실제로 비어')" "0"

# With no `gh` reachable the run reports "조회 못 함" even though a readable cache file
# sits right there — a cache read would have silently rescued this and reported the stale
# list as current. $no_gh_dir (not a raw PATH like /usr/bin:/bin) is the hermetic "gh
# missing" simulation — #535 already found that guessing which system dirs lack gh breaks
# wherever gh happens to actually live there (this file's own CI run, on GitHub-hosted
# Ubuntu, is exactly that case).
got="$(env PATH="$no_gh_dir" python3 "$script" --cwd "$tmp/gh" 2>/dev/null | grep -c '조회 못 함')"
check "an unreachable gh is reported as such, never papered over by the cache" "$got" "1"

# === 6. on-demand full collection fetches the backlog ==============================
# #757 — full collection must still fetch the live backlog; its body field is requested
# only if the session touched paths in the window (see test-next-candidate.py).
make_stub "echo called >> '$tmp/gh-calls'; echo '[]'"
out="$(env PATH="$stub_dir:$PATH" python3 "$script" --cwd "$tmp/gh" 2>/dev/null)"
check "full collection fetches the backlog" "$([ -e "$tmp/gh-calls" ] && echo called || echo none)" "called"
check "empty backlog renders as genuinely empty, not unconsulted" "$(printf '%s' "$out" | grep -c '실제로 비어')" "1"

# === 7. maintenance-ratio metric is collected (#755) ================================
# The fixture repo's own "init" commit touched f.txt, not a SKILL.md/agents body, so the
# metric line must appear (any repo with at least one commit has a well-defined ratio).
check "collector carries the maintenance-ratio metric" "$(printf '%s' "$out" | grep -c '유지보수 비율')" "1"

# === 8. open PR links on backlog lines (#880) =======================================
# `issue list` and `pr list` answer differently: #10 is closed by an open PR, #11 is not.
pr_issues='[{"number":10,"title":"linked","labels":[],"updatedAt":"2026-08-15T00:00:00Z"},{"number":11,"title":"unlinked","labels":[],"updatedAt":"2026-08-15T00:00:00Z"}]'
pr_list='[{"number":900,"url":"https://github.com/example/example/pull/900","body":"","closingIssuesReferences":[{"number":10,"url":"https://github.com/example/example/issues/10"}]}]'
make_stub "case \"\$1 \$2\" in
  'issue list') echo '$pr_issues' ;;
  'pr list') echo '$pr_list' ;;
  *) exit 1 ;;
esac"
out="$(env PATH="$stub_dir:$PATH" python3 "$script" --cwd "$tmp/gh" 2>/dev/null)"
l10="$(printf '%s' "$out" | grep '#10 ')"
l11="$(printf '%s' "$out" | grep '#11 ')"
check "linked issue shows its open PR" "$(printf '%s' "$l10" | grep -c 'PR #.*진행 중')" "1"
check "unlinked issue carries no PR mark" "$(printf '%s' "$l11" | grep -c 'PR #')" "0"
check "successful PR lookup prints no failure line" "$(printf '%s' "$out" | grep -c 'PR 연결 조회 못 함')" "0"

make_stub "case \"\$1 \$2\" in
  'issue list') echo '$pr_issues' ;;
  *) exit 1 ;;
esac"
out="$(env PATH="$stub_dir:$PATH" python3 "$script" --cwd "$tmp/gh" 2>/dev/null)"
check "failed PR lookup is reported once as unconfirmed" "$(printf '%s' "$out" | grep -c 'PR 연결 조회 못 함')" "1"
check "failed PR lookup still lists the issues" "$(printf '%s' "$out" | grep -c '^  #1[01] ')" "2"
check "failed PR lookup marks no PR link" "$(printf '%s' "$out" | grep -c '← PR')" "0"

if [ "$fail" -eq 0 ]; then
  echo "OK: all ${pass} next-goal collector cases passed"
  exit 0
fi
echo "FAILED: ${fail} of $((pass + fail)) cases" >&2
exit 1
