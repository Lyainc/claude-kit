# claude-kit Validation Commands

Full command list for validating claude-kit changes. Split out of `CLAUDE.md` (2026-07-06) so the
project's always-loaded memory file stays lean — this doc is loaded on demand, not on every turn.
`CLAUDE.md`'s `## Validation` section now just points here.

Run the commands relevant to whatever you touched; `check-test-exitcode.py` (below) runs the whole
list in one shot as a local pre-push convenience. `scripts/check-ci-coverage.py` and
`scripts/check-test-exitcode.py` read the `## Validation` heading + fenced block below directly —
keep that heading text and the fence intact if you edit this file.

## Validation

```bash
# #817: one copied plugin at a time, isolated HOME/env/cwd, actual script exits/output.
uv run --no-project python3 scripts/check-isolated-plugins.py
# Expected: Copied-package deterministic validation: PASS; native install/discovery and guidance invocation: UNVERIFIED

# JSON 유효성 검사
python3 -m json.tool .claude-plugin/marketplace.json > /dev/null
python3 -m json.tool thinking-tools/.claude-plugin/plugin.json > /dev/null
python3 -m json.tool obsidian-vault-manager/.claude-plugin/plugin.json > /dev/null
python3 -m json.tool vault-bridge/.claude-plugin/plugin.json > /dev/null
python3 -m json.tool feedback-loop/.claude-plugin/plugin.json > /dev/null
python3 -m json.tool thinking-tools/plugin.json > /dev/null
python3 -m json.tool obsidian-vault-manager/plugin.json > /dev/null
python3 -m json.tool vault-bridge/plugin.json > /dev/null
python3 -m json.tool feedback-loop/plugin.json > /dev/null
python3 -m json.tool thinking-tools/.codex-plugin/plugin.json > /dev/null
python3 -m json.tool obsidian-vault-manager/.codex-plugin/plugin.json > /dev/null
python3 -m json.tool vault-bridge/.codex-plugin/plugin.json > /dev/null
python3 -m json.tool feedback-loop/.codex-plugin/plugin.json > /dev/null
python3 -m json.tool .agents/plugins/marketplace.json > /dev/null

# 마켓플레이스 거버넌스 가드 (#134): version-sync drift(block) + CI 커버리지(block — #175 --strict 승격)
python3 scripts/check-version-sync.py --self-test
# Expected: OK: all 7 version-sync self-test cases passed (+ missing-manifest mode + --fix reconcile check)
python3 scripts/check-version-sync.py
# Expected: OK: version-sync clean — 4 plugin(s), no drift (root: ...)
python3 scripts/check-codex-portability.py --self-test
# #862: pointer/full fallback, version/eligibility/start-evidence gates and bounded completion
# clauses are also checked by removal, weakening, wrapping and section-boundary mutations.
# Expected: OK: all 42 Codex native-question self-test cases passed
python3 scripts/check-codex-portability.py
# Expected: OK: Codex portability clean — 19 skills classified (19 supported, 0 unsupported)
# drift 시 exit 1, manifest 누락 시 exit 3 = 릴리스 차단.
# marketplace.json은 plugin.json에서 derived — drift 시 `--fix`로 plugin.json 기준 동기화:
#   python3 scripts/check-version-sync.py --fix
python3 scripts/check-ci-coverage.py --self-test
# Expected: OK: all check-ci-coverage self-test cases passed
python3 scripts/check-ci-coverage.py
# Expected: CI coverage: N/N docs/VALIDATION.md-registered tests run in validate.yml.
#   OK: every registered test is wired into CI.
# (gap=0.) CI runs this as `check-ci-coverage.py --strict` (#175): a coverage gap now BLOCKS
# (warn-mode 도입은 #134, gap 0 도달 후 #175에서 --strict 승격).

# 작업 규칙 minimal core 가드 (#216): claude-kit 특화 결정론 가드 + 외부 린터 위임.
# 각 check는 --self-test(인메모리 위반+clean fixture)로 검증, 실모드는 레포 스캔 FP=0.
# 규칙 본문/정책vs취향 기준은 rules/RULES.md, 재발 시 RCA는 rules/rca-checklist.md.
python3 scripts/check-type-optin.py --self-test
# Expected: OK: all check-type-optin self-test cases passed
python3 scripts/check-type-optin.py
# Expected: OK: check-type-optin clean — N markdown file(s) checked, ... no missing `type:`
python3 scripts/check-language-policy.py --self-test
# Expected: OK: all check-language-policy self-test cases passed
python3 scripts/check-language-policy.py
# Expected: OK: language-policy clean — 8 metadata source(s) checked, no Hangul ... N skill/agent body(ies) carry the language contract once
python3 scripts/check-banned-words.py --self-test
# Expected: OK: all check-banned-words self-test cases passed
python3 scripts/check-banned-words.py
# Expected: OK: banned-words clean — N file(s) checked, no violations (N banned term(s) enforced)
python3 scripts/check-error-label-drift.py --self-test
# Expected: OK: all check-error-label-drift self-test cases passed
python3 scripts/check-error-label-drift.py
# Expected: OK: error-label-drift clean — N file(s) checked, every E1-EN label matches
#   source-of-truth max E13 (obsidian-vault-manager/reference/vault-audit-rules.md)
# #385: E1-EN audit-error-type range guard. obsidian-vault-manager/reference/vault-audit-rules.md's
# `## E<N> —` headers are the single source of truth; every other E1-E<N> range label in the
# repo must match its max, judged per-paragraph so a partial range that mentions the current
# max elsewhere in the same paragraph (a versioned breakdown, a `--dod` scope note, a
# multi-line priority mapping) is not flagged — only docs/plans/** and docs/discussions/**
# (dated historical records) are excluded by path.
python3 scripts/check-claude-md-attribution.py --self-test
# Expected: OK: all check-claude-md-attribution self-test cases passed
python3 scripts/check-claude-md-attribution.py
# Expected: OK: claude-md-attribution clean — N single-plugin script attribution(s)
#   checked against 4 plugin(s), all exclusive as claimed
# #601: root CLAUDE.md single-plugin script-attribution drift guard. Same bug class as
# #385 above and #380 (hook count miscount) — CLAUDE.md's descriptive scope stops
# tracking reality once a guard/feature spreads from one plugin to several. Flags any
# `<plugin>는/은/가/이 \`<script>\`` mention in CLAUDE.md whose named script is NOT
# exclusively owned by that plugin's scripts/ tree (e.g. #601's `check-trigger-regression.py`
# called thinking-tools-only when all 4 plugins carry a copy).
# #689 entries in `docs/review-not-defects.md`: each module-level Anchor symbol
# and `test_*` Proof must still exist, paths stay inside the repo, so a stale owner-judged false-positive entry fails instead of rotting.
python3 scripts/check-review-not-defects.py --self-test
# Expected: OK: all check-review-not-defects self-test cases passed
python3 scripts/check-review-not-defects.py
# Expected: OK: check-review-not-defects clean - 4 entry(ies) checked
python3 scripts/check-agent-tools-field.py --self-test
# Expected: OK: all check-agent-tools-field self-test cases passed
python3 scripts/check-agent-tools-field.py
# Expected: OK: all N agent(s) declare `tools:`
# #472 BLOCK guard: an agent with no `tools:` frontmatter inherits every tool in the harness,
# regardless of what its body says it may do. Checks key existence only, on purpose — whether
# the listed tools match the body is the sibling guard below. Registered here by #577; before
# that it lived in scripts/ but ran in neither CI nor this list. #611's review found the
# emptiness half was never enforced: `^tools:\s*(.*)$` let `\s*` cross the newline, so a bare
# `tools:` followed by any other key captured THAT line as the value and passed — the exact
# #472 harm, green. Narrowed to `[ \t]*`, with the YAML block-list form checked separately so
# `tools:\n  - Read` still counts as non-empty.
python3 scripts/check-effort-field.py --self-test
# Expected: OK: all check-effort-field self-test cases passed
python3 scripts/check-effort-field.py
# Expected: OK: all N agent(s) declare `effort:`
# #648 BLOCK guard: same shape as check-agent-tools-field.py above, for */agents/*.md and
# the `effort:` key. Without it, an agent inherits the whole session's effort dial instead
# of a value tuned to what it actually does — #448 established effort-over-model-tier.
# Key existence + non-emptiness only; the value itself is a manual judgment call (see
# #648's issue body). #648 originally mandated the same key on */skills/*/SKILL.md too;
# #751 measured on Opus 5 / Sonnet 5 that a SKILL.md effort: differing from session ambient
# regenerated the whole main-context messages cache, so the skill side of this guard was
# dropped. #770 narrowed it: Fable 5.1+, Opus/Sonnet 5.5+ and Haiku 5.5 keep the cache
# across an effort change (on Bedrock, Google Cloud Agent Platform and the Claude apps
# gateway from Claude Code 2.1.347); CLAUDE_CODE_DISABLE_EXPERIMENTAL_BETAS and HIPAA are
# the only exceptions.
# check-skill-token-budget.py reports (never blocks) a skill that sets one; agents are
# exempt in every environment — a subagent's own context never touches the main cache.
python3 scripts/check-agent-nonresponse-clause.py --self-test
# Expected: OK: all check-agent-nonresponse-clause self-test cases passed
python3 scripts/check-agent-nonresponse-clause.py
# Expected: OK: all N Agent-delegating file(s) state the no-response fallback
# #647: the skills that spawn a subagent and then WAIT on its report documented only two
# failure modes — "the call fails" and "policy blocks it". On 2026-08-15 three spawned
# subagents stayed alive, emitted only idle notifications, and never returned a final
# report: no error, no timeout, so no documented condition fired and a human had to notice.
# Each of those files now carries one shared clause ("only idle notifications and no final
# text after one re-request" → treat as unavailable, take the existing inline fallback), and
# this guard asserts the clause is still there. Content assertion only — a single observation
# does not justify detection code or a reproduction harness, so nothing here tries to spot the
# mode at runtime. The file list inside the script is explicit and hand-maintained on purpose:
# a new Agent-delegating skill is added by hand, like its fallback paragraph.
python3 scripts/check-agent-tools-usage.py --self-test
# Expected: OK: all 58 check-agent-tools-usage self-test cases passed
python3 scripts/check-agent-tools-usage.py
# Expected: OK: all N agent(s)/skill(s) declare exactly the tools their body uses
# #577: the declared set and the body must agree, in both directions. UNDECLARED (body says
# "use AskUserQuestion" but `tools:` omits it) makes that branch dead prose — found live in
# vault-searcher.md's .vault-link recovery. UNUSED (`tools:` grants Write/Grep that the body
# never names) re-creates the over-permission #472 exists to prevent — found live in
# vault-file-organizer.md. The two directions match on deliberately different signals: an
# imperative (`use X`, `call X`, `X(`, negations excluded sentence-wide) for UNDECLARED, a bare
# mention anywhere for UNUSED. Fenced code and HTML comments are stripped first, and usage is
# never inferred from a shell command — a body must NAME the tools it relies on, which is what
# CLAUDE.md's "Adding a New Agent" §2 already asks for. A markdown link to a relative `.md` file
# (this repo's own cross-reference convention, e.g. "read [the portability contract]
# (../../reference/codex-portability.md)") counts as an UNDECLARED/UNUSED `Read` the same way —
# found live in 5 SKILL.md files whose Codex-portability sentence linked a `.md` reference with
# no `Read` grant (#758). A third finding, CONTRACT, covers what
# the weak UNUSED signal structurally cannot: a body claiming the Write Role Contract while
# `tools:` grants Write/Edit/NotebookEdit — the sentence stating the prohibition contains the
# word `Write`, so a bare-mention check always passes it.
# #611 widened the same guard to `*/skills/*/SKILL.md` and its `allowed-tools:` key, which had
# no equivalent check at all: adversarial-review and expert-panel were directing a mandatory
# backlog-prefilter shell step with no Bash grant, and 17 skills across all 4 plugins carried
# grants their bodies never name. One splitter reads both conventions (agents comma-separated,
# skills space-separated) by breaking on commas AND whitespace outside parentheses. Two rules
# differ by scope: MISSING (no usable `allowed-tools:` — absent, or present but empty — so the
# skill inherits every tool in the harness) is skills-only because check-agent-tools-field.py
# above already owns the agent side (an agent instead falls through with an empty set, so
# UNDECLARED still reports what its body reaches for),
# and CONTRACT is agents-only because the skills that name the Write Role Contract are the
# main-context writers it authorises — firing there would block exactly the right holders.
# #634 added the one exception to "never infer a tool from a shell command": a SKILL.md with a
# ```bash/```sh/```shell TAGGED fence and no Bash grant is UNDECLARED on the fence alone, which
# closes #611's own recurrence path (its headline pair hid in exactly that blind spot and was
# found by hand). Untagged fences are excluded — YAML and output templates dominate them. The
# scan walks fences rather than regex-matching lines, because two shapes are not calls at all:
# a fence inside an HTML comment (a commented-out step) and a ```bash nested in a longer
# ````markdown block (sample text). The asymmetry is deliberate and pinned by self-test — a
# fence exposes a MISSING grant but never evidences a declared one, so a fenced skill that
# never names Bash in prose still reports UNUSED.
# Measured at introduction: 11 of 19 skills carry a tagged shell fence and all 11 already
# declared Bash, so the rule flags nothing; the same scan over agents also flagged nothing
# (2 of 4 have a tagged fence, both with Bash), which is why extending it later is one line.
# #620 added UNCONTRACTED, CONTRACT's inverse: CONTRACT only fires on a body that CLAIMS the
# contract, so an agent that never heard of it stayed invisible while documenting vault writes
# the hook denies. An agent holding Write/Edit/NotebookEdit whose body names the vault PATH
# (`~/vault`, not the bare word — that fires on an agent merely routing vault work to
# vault-searcher, which could then only go green by reciting a contract it has no duty under)
# and never names the contract is now reported — vault-file-organizer.md was the live find,
# and fixing it to the draft-handoff shape is what took the rule back to zero.
# pre-commit shim install-path guard (#651): scripts/hooks/pre-commit (#637) never runs
# anywhere until something writes .git/hooks/pre-commit, and .git/hooks is untracked.
# scripts/install-hooks.sh is the one documented install path (CONTRIBUTING.md
# Prerequisites); this re-extracts the shim verbatim from scripts/hooks/pre-commit's own
# header comment and compares it against whatever is actually installed (P12 — existence
# is not enough). MISSING (fresh clone, CI, not-yet-installed) is exit 0, informational —
# a hook that legitimately cannot be installed must not fail the check. STALE (installed
# but content drifted) is exit 1. Case 9 (#659) cross-checks install-hooks.sh's awk
# extraction against extract_shim() on the live source — the awk program is read out of
# install-hooks.sh at test time, not a second hardcoded copy, so a drift in either
# extractor's indent pattern is caught instead of two independently-stale literals agreeing
# with each other.
python3 scripts/check-hooks-installed.py --self-test
# Expected: OK: all 9 check-hooks-installed self-test cases passed
python3 scripts/check-hooks-installed.py
# Expected: ...

python3 scripts/check-skill-reference-drift.py --self-test
# Expected: OK: all 78 check-skill-reference-drift self-test cases passed
python3 scripts/check-skill-reference-drift.py
# Expected: OK: all N skill reference(s) resolve — N file(s) across N root(s), N external
#   root(s) absent, N deliberate fallback(s) exempt
# #637: a hardcoded skill name must resolve to a skill that exists. #562 renamed
# `completion-condition` -> `next-goal`; every reference inside this repo was updated, and the
# one that crossed the repo boundary — local-harness's skills/session-close/SKILL.md, which
# calls the skill by hardcoded qualified name — sat broken for 7 DAYS before being found by
# hand, with the documented fallback text stale in the same edit (it pointed at the dead name
# too, so the recovery path was broken as well). Nothing failed at runtime only because installs
# are pinned at a release predating the rename, where the OLD name still resolves — the break is
# armed for the next release, not absent.
# The external consumer is therefore the point, not an extra: every sibling guard scans this
# checkout only, which is exactly why check-trigger-regression.py missed it. The default is
# `local-harness/skills` beside the primary checkout, also when run from a linked worktree.
# Repeat `--external-root PATH` (must exist) to ADD consumer roots; `--no-default-external-roots`
# drops the default. A missing default root prints a one-line stderr NOTICE and is counted in
# the summary, without failing other contributors' scans (exit status unchanged);
# --sync-releasing leaves the checklist untouched when any external root is absent.
# Internal sources and declarations use tracked plus nonignored untracked Git files, so
# ignored worktrees/local state cannot introduce stale references or hide missing declarations.
# Non-Git fixtures retain a filesystem walk; external consumer roots retain their wider scan.
# Two failure modes: a CALL fails loudly at runtime (`Unknown skill`), while a hook MATCHER
# (`case "$skill" in thinking-tools:next-goal|next-goal)`) fails OPEN and SILENT — the arm stops
# matching, the hook still exits 0, and nothing reports that its reason for existing is off.
# The scan is deliberately wider outside this repo than inside it, on measurement: a repo-wide
# prose scan flags 6 qualified mentions and all 6 are legitimate past-tense records (a CHANGELOG
# line for a retired skill, two dated docs/discussions transcripts, a reference doc describing a
# deleted agent), so in-repo only the call form plus qualified names in *.sh count. A consumer's
# skill file has no historical archive behind it, so there EVERY qualified token counts, prose
# included — which is what catches the stale-fallback half of #562, since that sentence had no
# call syntax at all. Agents share the catalogue (`<plugin>:<name>` is the qualified form for
# both), and a plugin this repo does not ship is skipped rather than judged.
# Two more surfaces, both added after a fresh-context review found the guard blind to them.
# (a) An agent's `skills:` frontmatter list hardcodes 9 names in thinking-facilitator.md alone,
# and it fails open and silent exactly like a hook matcher: rename the skill and the entry just
# stops granting it. Structured, so it is parsed, not pattern-matched off prose.
# (b) The slash form (`` `/next-goal` ``) is how a consumer names a skill in prose, and it is
# the shape the stale #562 fallback sentence has TODAY — the qualified-token rule would leave
# it silent through the next rename. It cannot be scanned bare: of the 7 distinct slash names
# in the live external root, 4 are legitimately unresolvable (native `/goal`, `/code-review`;
# retired `/handoff`, `/capture` named as history), so EXTERNAL_SLASH_IGNORE carries those with
# a reason each, and the consumer's own skills resolve against its own declarations.
# A version-skew bridge that deliberately names both the old and the new skill is exempted by
# the DELIBERATE_FALLBACKS allowlist, reason inline; an entry that stops firing while its file
# is still scanned is reported as STALE, so an exemption cannot outlive its reason. The list is
# empty today — local-harness dropped its bridge once this guard existed to catch the next one.
python3 scripts/check-plugin-root-paths.py --self-test
# Expected: OK: all 14 check-plugin-root-paths self-test cases passed
python3 scripts/check-plugin-root-paths.py
# Expected: OK: plugin-root-paths clean — N SKILL.md + N agents/*.md checked, every
#   bundled-script invocation / plugin-internal pointer is ${CLAUDE_PLUGIN_ROOT}-anchored
# A SKILL.md code block runs with CWD = the CONSUMER's project, so a repo-relative call like
# `python3 feedback-loop/scripts/report.py 2>/dev/null` resolves ONLY inside this checkout —
# for every plugin-installed user it silently no-ops. Found live in retro/SKILL.md (4 call
# sites, shipped in v4.0.0). Scans source plugins only (dirs with a plugin.json), so any
# vendored third-party plugin cache is never touched. Markdown `../../reference/*.md` links are NOT
# flagged — those resolve relative to the SKILL.md file and stay correct once installed.
# #579 widens the same guard to agents/*.md with the OPPOSITE markdown-link judgment: an
# agent body is injected as a subagent's system prompt, not read relative to a file on disk,
# so `../reference/foo.md` or a bare `foo.md` (same directory) resolves nowhere once
# installed — found live in vault-searcher.md (#566). Scoped to agents whose `tools:` grants
# Read or Bash (no other tool can act on the pointer) and to backtick paths anchored at
# reference/scripts/hooks/, so human doc links, vault paths, and another plugin's own path
# are never flagged; fenced examples and HTML comments are stripped before scanning.
# Always-loaded/always-attached instruction budget guard (#454/#461 SKILL.md, widened to
# CLAUDE.md + agents/*.md by #473). For SKILL.md: auto-compaction re-attaches only the FIRST
# 5,000 TOKENS of an invoked skill and drops the rest silently, so a confirmation gate or an
# invariant living in the tail stops being in the instructions after one compaction. For
# CLAUDE.md (an always-loaded prefix) and agents/*.md: the rationale is dilution, not
# compaction — an unguarded instruction file only ever grows, and every line taxes compliance
# with every other instruction in it (obsidian-mind's CLAUDE.md hit 36KB/~9-10k tokens with no
# guard). Blocks on the whole file over 5,000 tokens for all three kinds, plus — SKILL.md
# only — any compaction-critical anchor (`## Rules`, every body `AskUserQuestion`) starting
# past that boundary. CLAUDE.md's own #473 overage (5,510 tokens) was fixed by moving
# lookup-only sections to docs/REFERENCE.md per its abandon-priority table, never by trimming.
# Counts with tiktoken `o200k_base` — the tokenizer #447's own measurements used — fetched
# ephemerally by `uv run --with`, so it is a dependency of this command and of nothing else.
# WITHOUT tiktoken the guard exits 2 and refuses a verdict rather than downgrading quietly;
# `--allow-estimate` opts into an indicative char-class run (0.86x-1.14x measured error).
# #454 preferred a dependency-free proxy; that was built first and rejected on measurement —
# the best two-parameter char model still spans 0.86x-1.14x, wide enough that it passed
# `add-policy` at a real 5,304 tokens and `audit` at 5,286 while reporting ~4,990/~4,870.
# `--list` prints every file's count and anchor offsets.
python3 scripts/check-skill-catalogue-drift.py --self-test
# Expected: OK: all check-skill-catalogue-drift self-test cases passed
python3 scripts/check-skill-catalogue-drift.py
# Expected: OK: skill-catalogue clean — N skill(s) checked, all listed in a root README.md
#   table row + their own plugin README.md, no `N개 스킬`/`스킬 N개` count drift
# #621: the issue's named root cause was "카탈로그가 소스보다 늦게 움직이는데 그걸 보는 가드가
# 없다" — no guard watched the skill catalogue, so a fixed drift (retired audit codes still
# advertised, a stale README skill list, a missing LICENSE) would just recur the next time a
# skill was added. CLAUDE.md's "Adding a New Skill" step 6 (#173) makes the root README.md
# skill table MANDATORY (docs/design/4-flow-catalog.md stays conditional, not enforced here).
# Two mechanical checks: every `*/skills/<name>/SKILL.md` name is a whole word in a TABLE ROW
# of its own plugin's root-README section, AND anywhere in `<plugin>/README.md`; and the exact
# `N개 스킬`/`스킬 N개` phrasing (both orders — CLAUDE.md writes the reversed one) matches the
# real file count in the plugin README and, when present, in CLAUDE.md's own `- **<plugin>**`
# Project Overview bullet. The root-README half is table-scoped because a deleted row usually
# leaves a prose mention behind, and section-scoped because 10 of the 19 skills are named in a
# second table that would otherwise cover for the deleted row. The plugin-README half stays
# loose on purpose: feedback-loop documents its three skills in prose + a file-layout table,
# and only the ROOT table is mandatory per step 6. Count checking is narrowly scoped too — a
# claim in any other shape (e.g. feedback-loop's "Four pieces ship together", which folds in
# the non-skill telemetry component) is left unchecked rather than guessed at by a general
# number parser. #729: an earlier revision also required the skill's name inside CLAUDE.md's
# own plugin bullet, inferred as the "same discoverability logic" as the mandatory root
# table — but step 6 never said that, and the inferred leg blocked a legitimate CLAUDE.md
# thinning refactor with 14 false positives while the two rule-backed legs stayed clean.
# Removed; the count check inside a present CLAUDE.md bullet is untouched (different axis).

# + Codex initial-list description total (SKILL.md only: `--context-window-chars N` uses 2% of a
# known context window; no option uses the documented 8,000-char fallback) + a 1,536-char harness
# listing-cap FAIL per SKILL.md description:. Agents remain outside the Codex skill listing and
# aggregate total. No new .github/workflows/validate.yml entry: both commands below were already
# registered/run there, so the new output rides the same CI line.
# + #750: every plugin SKILL.md must also fit Codex's 8,000-byte invoked-skill cap (whole file,
# frontmatter included, UTF-8 bytes). An explicit `$plugin:skill` call injects only that prefix,
# so this is a FAIL, independent of the token budget; `--list` prints each file's bytes.
uv run --with tiktoken python3 scripts/check-skill-token-budget.py --self-test
# Expected: OK: all 79 check-skill-token-budget self-test cases passed
uv run --with tiktoken python3 scripts/check-skill-token-budget.py
# Expected: OK: skill-token-budget clean — N file(s) checked (SKILL.md/agents/*.md/AGENTS.md/CLAUDE.md),
#   every one within 5000 tokens, SKILL.md gates inside the window [o200k_base] (largest ...);
#   every SKILL.md within 8000 bytes
# To verify a known host/model window: append `--context-window-chars N`; the description total
# is then capped at `floor(N * 2 / 100)` instead of 8,000.
# #758: alongside the repo-wide description total, the same run also prints a per-plugin
# breakdown (WARN only, never a second gate — the aggregate check above stays the sole hard
# block) since Codex installs/lists each of the 4 plugins (thinking-tools, obsidian-vault-manager,
# vault-bridge, feedback-loop) as its own unit:
#   ! per-plugin description chars (WARN only — Codex installs/lists each as its own unit):
#     feedback-loop: N chars
#     obsidian-vault-manager: N chars
#     thinking-tools: N chars
#     vault-bridge: N chars

python3 scripts/check-release-failure-notify.py --self-test
# Expected: OK: all check-release-failure-notify self-test cases passed
python3 scripts/check-release-failure-notify.py
# Expected: OK: .github/workflows/auto-release.yml has a failure-notify job
#   (`notify-failure`) gated on failure() with issues:write + gh issue create.
# #642: auto-release.yml is push-triggered, so a failure never shows up as a PR check —
# it failed silently on every main push for 12 days (40 runs) before a human noticed main
# had drifted ahead of the last tag. Guards that the workflow's `notify-failure` job (gated
# on `if: failure()`, holding `issues: write`, calling `gh issue create`) stays wired.

python3 scripts/check-test-exitcode.py --self-test
# Expected: OK: all check-test-exitcode self-test cases passed
# (real mode `python3 scripts/check-test-exitcode.py` RUNS every registered Validation
#  command — local pre-push convenience; intentionally NOT wired into CI to avoid re-running
#  the suite recursively. `--list` prints the extracted commands without running them.)
python3 scripts/run-linters.py --self-test
# Expected: OK: all run-linters self-test cases passed
# (real mode `python3 scripts/run-linters.py` delegates to ruff/prettier/shellcheck IF
#  installed + configured, else graceful-skips; style/taste lives in ruff.toml/.prettierrc,
#  never hardcoded — #216 claude-kit-work-rules/constraint-4, claude-kit-work-rules/constraint-6.)
# #456: a per-linter skip is graceful, but a run where EVERY linter skipped inspected
# nothing, and exits 2 refusing a verdict rather than reporting the exit 0 it used to.
# Real mode therefore exits 2 on a machine with no ruff/prettier/shellcheck — which is why
# only `--self-test` is registered here: the self-test pins the refusal (verdict function +
# its wiring through main(), including --json) without needing a linter installed. Same
# refuse-rather-than-degrade shape as check-skill-token-budget.py's exit 2 above (#454).
uv tool run ruff check .
# Expected: All checks passed!
# #809: hooks and skills run on the system python3 (3.9 on macOS) but CI runs 3.12, so a
# 3.10-only annotation (`dict | None`) passed CI twice (#779, #807). ruff.toml targets py39
# with FA102, which flags such an annotation in any file, not only the paths a test imports.
# CI runs ruff alone rather than real-mode run-linters.py because the ubuntu runner ships
# shellcheck, which run-linters.py would then enforce too. Not caught: runtime-only 3.10 APIs
# such as `isinstance(x, int | str)` or `zip(strict=True)`.

# claude-review 침묵 방지 가드 회귀 (#451): 리뷰 job이 아무것도 남기지 않고도 초록불이던
# 문제 — Checks 탭에서 "리뷰했는데 지적이 없음"과 "리뷰가 안 돎"이 같은 체크로 보였다.
# 이제 판정은 PR 리뷰 객체(APPROVE / REQUEST_CHANGES)이고, verify step이 이번 라운드의
# 리뷰 객체를 세서 0이면 job을 실패시킨다. 그 세는 로직(jq 필터)을 워크플로에서 EXTRACT해
# 실제 jq로 픽스처에 돌린다 — 이전 라운드 리뷰, 다른 head의 리뷰, 사람 리뷰, DISMISSED
# 리뷰가 이번 라운드를 만족시키면 안 되고, self-test는 범위 절 하나를 뺀 변이 필터가
# 반드시 어떤 픽스처에서 걸리는지 확인한다. 나머지는 정적 확인: step 존재 + `if: always()`
# + 0에서 nonzero, 리뷰어의 `--json-schema` 출력과 PR 쓰기 도구 부재, submit step의
# `if: always()`, `paths:` 필터 부재(required check가 스킵되면 영구 pending), 빈 SINCE 실패,
# concurrency 그룹. jq 부재는 skip이 아니라 exit 2 — 스스로 꺼지는 검사가 이 파일이 잡으려는
# 바로 그 실패다.
python3 scripts/test/test-review-silence-guard.py --self-test
# Expected: OK: all 8 review-silence-guard self-test cases passed
python3 scripts/test/test-review-silence-guard.py
# Expected: OK: all 24 review-silence-guard checks passed.
# CI 리뷰 판정 제출기 회귀: scripts/submit-ci-review.py가 리뷰어의 JSON을 리뷰 1건으로 바꾼다.
# P0/P1이면 REQUEST_CHANGES + diff 안 라인만 인라인, 없으면 APPROVE(LGTM), 본문은 모든
# 지적과 `Reviewed head:` 줄을 담고, 비었거나 깨진 출력은 게시 전에 거부(승인으로 세탁 금지).
python3 scripts/submit-ci-review.py --self-test
# Expected: OK: all 8 submit-ci-review self-test cases passed

# 서브에이전트 git 부수효과 가드 회귀 (#209): scripts/subagent-git-guard.sh PreToolUse Bash
# 훅이 subagent context의 git commit/push·gh pr create|merge를 deny하는지 검증 (인메모리
# 위반 + clean fixture, FP=0; 메인 컨텍스트·git 읽기·따옴표 멘션은 통과). 규칙은 rules/RULES.md §1.
# 활성화는 per-developer: rules-checklist-hook.sh처럼 .claude/settings.json에 PreToolUse(Bash)로
# 직접 배선 (스니펫은 scripts/subagent-git-guard.sh 헤더 주석 참조 — .claude/는 gitignore).
python3 scripts/test/test-subagent-git-guard.py
# Expected: OK: all cases passed

# no-PyYAML guard 회귀 (#259 review P1): scripts/no-pyyaml-guard.sh가 .py 쓰기의 PyYAML
# import를 deny + (telemetry opt-in 시) rule_fire emit하는지 — deny/allow/warn/off + regex
# 경계(yamllint 등 FP) + emit on/off. G19 add-policy dogfood 산출이자 G20 rule_fire reference
# emitter라, 다른 가드(subagent-git-guard/event-logger)처럼 회귀 게이트를 보유.
bash scripts/test/test-no-pyyaml-guard.sh
# Expected: OK: all no-pyyaml-guard cases passed (12)

# 워크트리 격리 가드 회귀 (#594): scripts/worktree-isolation-guard.sh PreToolUse Write|Edit
# 훅이 "메인 체크아웃 + 기본 브랜치" 쓰기만 경고하는지 — 실제 git repo와 실제 linked worktree를
# 임시 디렉토리에 만들어 검증한다 (탐지가 git-dir vs git-common-dir와 기본 브랜치 해석에
# 전적으로 기대므로 손으로 만든 fixture로는 정직하게 안 걸린다). 침묵해야 하는 세 경우
# (linked worktree·feature 브랜치·gitignore 경로) + 모드 매트릭스 + (세션, repo)당 1회 dedup을 핀.
bash scripts/test/test-worktree-isolation-guard.sh
# Expected: OK: all worktree-isolation-guard cases passed (N)

# build-spec Phase 0 백로그 prefilter (#489): open+closed 전량을 셸에서 읽고 예산 안의
# 다이제스트만 내보내는지 — 특히 (1) 닫힌 후보가 다이제스트에 실제로 렌더되는지(#489의 요지),
# (2) 코퍼스를 못 읽었을 때 빈 문자열이 아니라 `[backlog-scan SKIPPED]` 줄을 내는지.
# (2)가 빠지면 "스캔했는데 충돌 없음"과 "스캔이 안 돎"이 출력상 구분되지 않는다(#443·#447 클래스).
python3 thinking-tools/scripts/backlog-prefilter.py --self-check
# Expected: self-check ok

# issue-raise 템플릿 헤딩 기계적 검증 가드 (#563): Phase 2(조립)와 Phase 3(승인) 사이에서
# 초안의 `## ` 헤딩을 템플릿의 `## ` 헤딩과 텍스트·순서(`(선택)` 마커 포함)로 순서 보존 정렬 비교.
# 선택 헤딩(issue-template.py의 is_optional과 같은 판정, `.yml` 폼은 `--optional-from`)만
# 초안에서 빠져도 통과(#774) — 필수 누락·순서 뒤바뀜·추가·텍스트 변경은 종류별로 실패.
# LLM 호출 없는 순수 파이썬(backlog-prefilter.py와 같은 철학). #562에서 실제 발생한 결함
# (`## 제안 (선택)` → `## 제안`, 마커 누락)을 self-test 회귀 케이스로 고정.
python3 thinking-tools/scripts/check-heading-match.py --self-test
# Expected: OK: all check-heading-match self-test cases passed

# issue-raise 템플릿 탐색·섹션 추출 (보편성): 이 repo의 `bug.md`/`feature.md`를 하드코딩하는 대신
# 저장소가 실제로 가진 것을 읽는다 — GitHub 기본 스캐폴드 이름(`bug_report.md`), `.yml` 이슈 폼
# (`## ` 헤딩이 0개라 그냥 읽으면 빈 본문이 됨), 템플릿 없음까지 세 모양 전부. 선택 섹션 판정도
# `(선택)` 한국어 고정이 아니라 폼의 `validations.required`와 헤딩 말미 괄호로 언어 무관하게 낸다.
python3 thinking-tools/scripts/issue-template.py --self-test
# Expected: OK: all 22 issue-template self-test cases passed

# build-spec Seed append 가드 (PreToolUse Write|Edit 훅의 판정부): Seed를 작업 로그로
# 만드는 편집 한 가지 모양 — 기존 텍스트가 새 텍스트 안에 통째로 살아남고(교체 아님, 덧대기)
# 덧댄 부분이 작업 기록 어휘(날짜·과거형 보고·리뷰 출처)를 담은 것 — 만 deny한다.
# 두 방향의 오탐이 각각 가드를 무력화한다: 날짜만 보면 정당한 근거 표기("확정한다(2026-09-16
# 사용자 결정)")가 걸려 refine 라운드가 막히고, 덧대기만 보면 신규 제약 추가가 전부 걸린다.
# 그래서 신규 리스트 항목·신규 키로 시작하는 추가(구조 성장)는 면제한다. 실측: 실사용 Seed
# 1건(999줄·18커밋)의 순수 추가 hunk 13개 중 4개 deny, 그중 3개가 노린 모양.
# 단 면제되는 키는 templates/SEED_SPEC.yaml이 그 위치에 정의한 것뿐이다(#767) — 최상위든
# constraint 항목 안이든 `status:` 같은 템플릿 밖 키를 새로 넣으면 deny, 기존 파일에 있던 키는 안 본다.
# 기존 Seed에서 constraints[]/success_criteria[]의 constraint-N/acceptance-N id가 편집 뒤 사라지면 deny(#780 seed-relations-graph/constraint-3) — 다른 Seed의 relations.refines가 그 id를 가리킨다. 템플릿 경로는 면제.
python3 thinking-tools/scripts/seed-append-check.py --self-test
# Expected: OK: all 79 seed-append-check self-test cases passed

# Seed 읽기 가드 self-test — metadata 실행 전 Seed 본문 Read/cat은 같은 기록에서 Seed당 한 번 deny (Claude 메인·서브에이전트 기록과 Codex rollout 모두), `--inject`(Claude 등록)는 metadata를 대신 실행해 additionalContext로 붙이고 실패할 때만 deny (#973), 그리고 `--post`: Bash 출력에 Seed 본문이 metadata 없이 나오면(식별 불가 포함) block 피드백
python3 thinking-tools/scripts/seed-read-check.py --self-test
# Expected: OK: all 254 seed-read-check self-test cases passed

# 릴리스 도구 self-test (lockstep bump + 플러그인별 노트 생성) — RELEASING.md 참조
python3 scripts/bump-version.py --self-test
# Expected: OK: all bump-version self-test cases passed
python3 scripts/gen-release-notes.py --self-test
# Expected: OK: all gen-release-notes self-test cases passed
# 릴리스 트리거 정책 (#382): `release` 라벨 = 주 트리거, 미릴리스 user-visible 커밋 10개 =
# 백스톱, docs/chore는 세지도 트리거하지도 않음. bump는 커밋에서 도출(breaking>feat>나머지).
# 순수 함수로 핀 — git 없이 합성 커밋 리스트로 정책 자체를 테스트한다.
python3 scripts/next-version.py --self-test
# Expected: OK: all 25 self-test cases passed

# auto-release.yml 트리거 회귀 (#493): 머지 후에 붙인 `release` 라벨이 어떤 경로로도 안
# 읽히던 결함 — `pull_request: closed`는 머지 순간 한 번만 발화하고, 라벨을 나중에 붙여도
# `pull_request: labeled`가 트리거 목록에 없어 워크플로가 아예 안 깨어났다(실증: PR #488).
# 고침은 `types: [closed, labeled]`뿐 — 기존 `if:`(merged==true + release 라벨 포함)가
# `labeled` 이벤트에서도 그대로 안전하게 맞아떨어진다(payload가 라벨 추가 후 상태를 반영).
# 라이브 YAML을 정적으로 파싱해 그 3가지(types에 labeled 포함, if가 merged+라벨 조건 유지,
# decide 스텝이 pull_request 이벤트에 대해 무조건 --labeled를 넘기는지)를 핀한다.
python3 scripts/test/test-auto-release-trigger.py --self-test
# Expected: OK: all 10 self-test cases passed
python3 scripts/test/test-auto-release-trigger.py
# Expected: OK: auto-release.yml #493 fix intact (7 checks)

# 플러그인 스펙 전체 검증 (frontmatter·hooks 스키마 포함)
# claude plugin validate  # Claude Code 설치 환경에서 실행

# 마켓플레이스·플러그인 strict 검증 (#873) — marketplace.json 루트의 스키마 밖 필드나 매니페스트 경고를 잡는다.
# CI는 seed-board-mods job의 고정 버전 Claude Code CLI(2.1.296)로 같은 명령을 돌린다. CLI가 없는 로컬에서는 건너뛴다.
claude plugin validate . --strict
claude plugin validate thinking-tools --strict
claude plugin validate obsidian-vault-manager --strict
claude plugin validate vault-bridge --strict
claude plugin validate feedback-loop --strict
# Expected: ✔ Validation passed

# 스킬 파일 존재 확인
find thinking-tools/skills -name "SKILL.md" | sort
find obsidian-vault-manager/skills -name "SKILL.md" | sort

# vault-bridge pre-write-guard regression (Write Role Contract + naming, incl. notes/*.base ext for #118
# /base skill, and the #381 Bash bypass: subagent `echo > vault/x.md`/mv/tee/cd+redirect are denied while
# reads — grep/cat/`cd vault && git status`/`cp vault/x.md /tmp/` — must stay FP-free)
python3 vault-bridge/scripts/test/test-pre-write-guard.py

# vault path resolution regression (#613/#616) — VAULT_BRIDGE_VAULT_ROOT > VAULT_BRIDGE_VAULT_PATH
# > ~/vault must resolve identically across pre-write-guard.sh, the Python helpers, and
# obsidian-vault-manager's ovm-primitives.sh (the one place that used to fall straight to
# $HOME/vault, ignoring both env vars — breaking /audit for non-default vaults and writing
# audit state to the wrong one). Case 9 (#763): a missing or non-Obsidian vault root gets a
# one-line notice from session-start-manifest.sh (still exit 0) and ovm-primitives.sh.
python3 vault-bridge/scripts/test/test-vault-path.py
# Expected: OK: all 9 vault-path cases passed

# vault-bridge manifest atomic-write self-test (#582) — manifest.json is written via
# temp-file + os.replace so a hard kill mid-write can never leave a torn manifest on
# disk; the two call paths that regenerate it (hooks/session-start-manifest.sh's
# automatic refresh, skills/vault-manifest-refresh's manual --force) both funnel through
# this same write. Simulates the kill at both boundaries (mid temp-file write, exactly
# at the replace) by monkeypatching os.fdopen/os.replace to raise, and asserts the
# original manifest content survives untouched in both cases.
python3 vault-bridge/scripts/generate-manifest.py --self-test
# Expected: OK: all generate-manifest self-test cases passed

# vault-bridge manifest type opt-in regression (v4 §2.2)
python3 vault-bridge/scripts/test/test-manifest-type-optin.py

# Manifest JSON/mtime race (#844): inject a second atomic write after the first
# generator loads old JSON. Its final content must match a full scan. Also covers
# replacement/deletion during loading, unchanged cache reuse, add/change/delete,
# subsecond mtimes, absent/corrupt cache recovery, and --force cache bypass.
# Edits between scanning and saving must be seen by the next incremental run,
# including subsecond edits, a late stale writer, and legacy fingerprint migration.
python3 vault-bridge/scripts/test/test-manifest-freshness.py

# vault-bridge manifest-candidates regression (#523, mirrors #468's OVM test-manifest-reads.py)
# — vault-searcher.md used to `Read` the whole manifest, overflowing the Read tool's 2,000-line
# cap and silently dropping 100% of wiki/ entries (alphabetically sorted last by
# generate-manifest.py). Pins: the real-scale repro precondition, that both
# manifest-domain-candidates.py and manifest-keyword-candidates.py recover every wiki/ entry by
# reading the manifest off disk directly, and that a downstream truncation of their own compact
# output is detectable (parse failure or candidate_count/length mismatch) rather than silent.
# #663 moved the truncation-observability + Mode 2 ranking contracts out of vault-searcher.md
# (token-budget saturation) into reference/manifest-recall.md; the pins followed. The self-test
# corrupts the canonical contract text in the reference doc and asserts the guards still FAIL.
python3 vault-bridge/scripts/test/test-manifest-candidates.py --self-test
# Expected: OK: all 23 manifest-candidate self-test cases passed
python3 vault-bridge/scripts/test/test-manifest-candidates.py
# Expected: OK: all manifest-candidate checks passed

# vault-bridge manifest global meta fields (references_in/out, recent_commits, type
# opt-in, in-place schema upgrade) — was never wired into docs/VALIDATION.md (#618 audit).
python3 vault-bridge/scripts/test/test-manifest-meta.py
# Expected: OK: all cases passed

# manifest-wiki-match.py regression (#645, split out of OVM's test-manifest-reads.py when
# /wiki's deployment unit moved OVM -> vault-bridge; a test follows the script it exercises).
# wiki/SKILL.md Phase 3 DEDUP used to `cat` the raw .vault-bridge/manifest.json (100+ KB on a
# real vault), silently truncated to a 2 KB harness preview before the model ever saw it. Runs
# the filter script against real temp fixtures (missing/unparseable/malformed/valid, plus the
# #528 real-scale 182-file/41-wiki shape), asserts its output stays under the 2 KB cut and
# serializes `scanned` before `wiki_entries`, then statically greps the live wiki/SKILL.md call
# site to pin that it never regresses back to a raw `cat`. Named differently from its OVM
# sibling on purpose: the two pin different contracts and must stay greppable apart.
python3 vault-bridge/scripts/test/test-manifest-wiki-match.py --self-test
# Expected: OK: all 3 self-test cases passed
python3 vault-bridge/scripts/test/test-manifest-wiki-match.py
# Expected: OK: all wiki-match checks passed

# vault-absent guard contract (#697 + #645 B1) — vault-bridge's standing contract is "vault
# directory missing = do nothing" (pre-write-guard.sh:52-54, session-start-manifest.sh both
# exit 0 on `[ ! -d ]`), but /vault-save and /wiki used to `mkdir -p` unconditionally, so the
# first call on a vault-less machine materialised a GHOST VAULT: the user sees a printed path
# and reads it as success, while session-start-manifest.sh has already exited for that session,
# so the vault never receives a manifest and every later manifest-dependent path (recall, DEDUP)
# degrades silently. Pins both directions per writing skill — the guard EXISTS and aborts, and
# no hardcoded vault-root `mkdir` survives anywhere in the body — since either alone is passable
# with the other broken. Self-test mutates the real skill bodies (guard deleted, abort softened
# into create-and-continue) and asserts the checks still FAIL.
python3 vault-bridge/scripts/test/test-vault-absent-guard.py --self-test
# Expected: OK: all 5 self-test cases passed
python3 vault-bridge/scripts/test/test-vault-absent-guard.py
# Expected: OK: all vault-absent-guard checks passed

# wiki frontmatter cross-plugin contract (#645 B3) — the /wiki move split the WRITER of
# `verified:`/`provenance:` (vault-bridge skills/wiki/SKILL.md) from its READER (OVM audit E12 +
# E2) across two deployment units. Nothing pinned that contract before, and its failure mode is
# silent: if the writer stops emitting `verified:` in the shape the auditor parses, the audit does
# NOT error — it just quietly stops flagging staleness, so the vault degrades while every scan
# reports success. Pins both sides (writer schema/always-write rules; reader field set, 90-day
# threshold, strict YYYY-MM-DD grammar, wiki/+type:wiki scope) and drives a real round trip over a
# temp vault through BOTH the production scan-summary.py path and the audit-validate.py oracle:
# a schema-conformant page yields no finding, while missing/unparseable/stale `verified:` and
# missing `provenance:` each get flagged.
python3 vault-bridge/scripts/test/test-wiki-frontmatter-contract.py --self-test
# Expected: OK: all 11 self-test cases passed
python3 vault-bridge/scripts/test/test-wiki-frontmatter-contract.py
# Expected: OK: all wiki frontmatter contract checks passed

# vault-commit message generation (status-transition aware)
python3 vault-bridge/scripts/test/test-vault-commit-message.py
# Expected: OK: all cases passed

# vault-bridge agent trigger-regression check (#338 — sibling to the thinking-tools
# check below, adapted for vault-bridge's single-line quoted `description: "..."`
# agent frontmatter with inline "KR triggers: ... EN triggers: ..." labels).
# Self-test the extractor:
python3 vault-bridge/scripts/test/check-trigger-regression.py --self-test
# Expected: OK: all 13 self-test cases passed
# Diff trigger sets between a base ref and the working tree (exit 1 = removals found):
python3 vault-bridge/scripts/test/check-trigger-regression.py origin/main
# Removals are reported (not hard-gated) — reviewer decides if intentional.

# vault-bridge SKILL.md trigger-regression check (#471 — routing-SSOT drift guard extended
# to the face the two checks above didn't cover: vault-bridge/skills/*/SKILL.md. 3 of its 4
# skills carry `disable-model-invocation: true` and are structurally skipped — no
# natural-language trigger surface to regress — leaving only vault-save guarded.)
python3 vault-bridge/scripts/test/check-skill-trigger-regression.py --self-test
# Expected: OK: all 7 self-test cases passed
python3 vault-bridge/scripts/test/check-skill-trigger-regression.py origin/main
# Removals are reported (not hard-gated) — reviewer decides if intentional.

# feedback-loop telemetry schema self-test (#217 — telemetry absorbed into feedback-loop)
python3 feedback-loop/scripts/validate-schema.py --self-test

# feedback-loop report.py latency_by_event regression gate (#164)
# + per-skill lifecycle view (never-fired / stale / bottom-N vs */skills/*/SKILL.md catalog, #203)
# + scan_skill_catalog cache-layout regression (#522): the plugin-cache install path
# (cache/{marketplace}/{plugin}/{version}/scripts/report.py) inserts a semver version
# dir the naive repo-shape glob reads as the plugin name (`4.0.1:retro`), so every
# real qualified_name match fails and the lifecycle view reports 100% never_fired —
# #477's "'/capture'·'/note' 호출 0회" citation traces back to exactly this view.
# + agent_spawn.name 위임 분포 뷰 (#706 후속 — 전문 에이전트별 건수 / general-purpose 비율 /
#   그중 subagent_type을 안 준 건수; agent_spawn(outcome=started) 전량 기준, 판정 위임 여부는
#   로그에 없음). subagent_type 미지정 호출은 하네스가 general-purpose로 돌리므로 general-purpose
#   비율에 포함되고, 미지정 수치는 그 부분집합이다 — 둘을 더하면 이중계산.
#   No new .github/workflows/validate.yml entry: this command was already registered/run
#   there, so the new self-test cases ride the same CI line — no separate wiring needed.
python3 feedback-loop/scripts/test/test-report.py
# Expected: OK: all cases passed
# event-logger meta-extractor unit test (extract_end_meta / extract_stop_meta)
bash feedback-loop/scripts/test/test-event-logger.sh
# Expected: OK: all event-logger meta-extractor cases passed

# plugin-map.json drift regression (#664): the map is a hand-maintained bare-name
# -> plugin lookup used by event-logger.sh's resolve_plugin() (event-logger.sh:128,
# called at :238/:257/:282 for skill_invoke/agent_spawn/command_run alike — all
# three share one resolver, contra the issue's original "command_run takes a
# different path" diagnosis). #664 traced a plugin=unknown mystery to four
# claude-kit-owned skills (issue-raise, next-goal, add-policy, distill) missing
# from the map; nothing enforced staying in sync with the skills/agents dirs it
# describes. Asserts every real skill/agent name has a map entry.
python3 feedback-loop/scripts/test/test-plugin-map-drift.py
# Expected: OK: plugin-map.json covers every skill/agent name (N checked)

# retro-telemetry helper regression (#294 — retro Phase-1 stamp + Phase-2 emit
# extracted from the SKILL.md inline bash to scripts/retro-telemetry.sh; this
# pins the schema-shaped emit line + duration null-fallback against drift).
# #580 rewrite: `stamp` no longer writes a /tmp file — it prints the start
# time to stdout and `emit` takes it as an explicit `start_ms` argument
# (Phase 1 and Phase 2 are separate Bash-tool calls, so no process/session id
# was ever stable enough to key a shared file on; $PPID drifted between the
# two calls within a single retro run, corrupting duration_ms to null and
# orphaning stamp files). Also pins the SKILL.md Phase-2 call site actually
# passing `$START_MS` first (#580) and the #528 batching shape.
bash feedback-loop/scripts/test/test-retro-telemetry.sh
# Expected: OK: all retro-telemetry cases passed

# retro-telemetry concurrent-session isolation (#529, #580). #529's original
# bug — concurrent sid-less sessions colliding on one shared /tmp stamp file —
# is now structurally impossible: #580 removed the file entirely, so there is
# no shared state left for two sessions to collide on. This drives N genuinely
# concurrent OS processes (not a forced interleaving of file operations, since
# there is no longer any file state to force an interleaving of) through
# stamp+emit and asserts no /tmp file ever appears, every session's
# duration_ms survives non-null, and the one thing that IS still shared — N
# processes appending to the same events-*.jsonl log at once — never produces
# a torn/corrupted line.
python3 feedback-loop/scripts/test/test-retro-telemetry-stamp-isolation.py
# Expected: OK: 6 concurrent stamp+emit sessions isolated, no /tmp file, no cross-session null, no torn writes

# events-dir resolution regression gate. The fallback was once plain `$PWD`, so a
# hook firing from a subdirectory built its own .claude-kit/telemetry/ there (5 stray
# copies accumulated, one under .github/ISSUE_TEMPLATE/). The rule is duplicated
# across 4 leaf-standalone scripts, so this asserts all of them together — a partial
# revert would silently split writers from readers. Case 6 pins #533: the primary
# override was misspelled CLAUDE_PROJECT_ROOT (the harness sets CLAUDE_PROJECT_DIR),
# so it silently never fired and every hook fell to git-toplevel-of-CWD — a session
# that `cd`s into an unrelated repo mid-session (e.g. ~/vault for /vault-commit)
# then wrote telemetry there instead, measured live 2026-08-03.
bash feedback-loop/scripts/test/test-events-dir-resolution.sh
# Expected: OK: all events-dir resolution cases passed

# gh-issues-cache.sh regression (#528 cache, #618 fail-open/fail-empty fix) — was
# never wired into docs/VALIDATION.md, so the #618 bug (a failed `gh` fetch and a
# genuinely-zero-open-issue backlog both printed bare "[]", which retro's dedup step
# then read as "no duplicates" and re-filed an already-open issue) shipped without CI
# catching it. Pins: fresh cache served without touching `gh`, a failed fetch is never
# cached AND is distinguishable from a genuine "[]" (nonzero exit + FAILED marker), a
# genuine zero-open-issue backlog still exits 0/caches/prints bare "[]", and an expired
# cache falls back to a live fetch.
bash feedback-loop/scripts/test/test-gh-issues-cache.sh
# Expected: OK: all gh-issues-cache cases passed

# feedback-loop SKILL.md trigger-regression check (#471 — routing-SSOT drift guard extended
# to a previously-unguarded face). feedback-loop's skills use a third description shape
# (single-line quoted, inline `Trigger: <phrase list>. Routing: ...` label) that neither the
# thinking-tools nor vault-bridge extractor's regex matches, hence its own script.
python3 feedback-loop/scripts/test/check-trigger-regression.py --self-test
# Expected: OK: all 7 self-test cases passed
python3 feedback-loop/scripts/test/check-trigger-regression.py origin/main
# Removals are reported (not hard-gated) — reviewer decides if intentional.

# sequence.py lifecycle-pair regression (#458) + same-label run-collapse (#598). The
# stream logs `started` and then `success`/`error` for the SAME call, and both rows used
# to enter the in-session n-gram window — so every single call produced an `X -> X`
# self-transition, and retro read that output as a WASTE signal, so the waste detector
# was reporting its own instrumentation as waste (`retro -> retro` = 19 over 7d for a
# skill that ran once per session). A second inflation survived that fix: N genuinely
# consecutive real calls to the same label still produced N-1 adjacent-pair matches, so
# one long isolated-subagent fan-out burst (expert-panel dispatching 9 personas in a row)
# outscored every real repeat in `--top=N`. count_ngrams now excludes same-label windows
# entirely; count_self_transition_runs reports them separately as ONE (label, run length)
# entry, so a length-2 run (real re-delegation candidate) and a length-9 run (fan-out)
# land in different buckets instead of one inflated count. The filter lives in
# sequence.py, NOT load_events: report.py's outcome mix legitimately counts both rows
# (calls vs completions). Pins the other direction too — real consecutive calls, `error`
# outcomes, and session boundaries must still count.
python3 feedback-loop/scripts/test/test-sequence.py
# Expected: OK: all N sequence lifecycle-pair + run-collapse checks passed.

# add-policy source gate + distill anti-capture floor (#459; retro's own rule-branch routing
# check retired with the branch itself, #639 — retro no longer surfaces a rule candidate at all).
# add-policy by design never re-judges worth-keeping, because its input contract assumed every
# candidate arrived already judged (user-stated, or distill-ruled). A third kind — one the AGENT
# inferred from the session — looked like a user one-liner and inherited that free pass: measured
# 8 add-policy runs vs 2 distill runs (2,245 events, 2026-06-23~07-30), 6 of the 8 through no
# distill at all. Two prose skills, so this is a static-content check like
# test-add-policy-routing.py: the gate's test must be OBSERVABLE (point at the user's utterance
# in the transcript) and run BEFORE classification/§6, the never-re-judge invariant must be
# restated where the gate is introduced (else the next editor reads it as a contradiction and
# reverts), and distill's DROP list must carry the recurrence floor + default-behavior + a bounded
# already-landed grep.
# §1 must also exempt the two already-judged kinds IN §1 ITSELF: a distill proposal carries no
# user utterance stating the rule, so a gate read as a bare binary bounces it back to the skill
# that sent it — and §1 is what compaction re-attaches, so a reference.md-only carve-out is not
# in front of the engine when the test is applied.
python3 feedback-loop/scripts/test/test-distill-gate-routing.py --self-test
# Expected: OK: all 29 self-test cases passed
python3 feedback-loop/scripts/test/test-distill-gate-routing.py
# Expected: OK: all 11 distill-gate-routing checks passed.

# add-policy layer-routing regression (G28 — add-policy is a prose skill, so this is a
# static-content check on the live SKILL.md: the SOFT reminder channel is routed by layer
# (stance/voice→~/.claude/CLAUDE.md, work-rule→~/.claude/rules) with a vanilla fallback
# (rules absent→CLAUDE.md) and a never-hardcode-the-rules/-structure clause. Guards the
# "both rules-present and rules-absent branches are described" claim against drift.
# #377 extends it to §6's native-memory duplicate scan — and since that scan ships as runnable
# bash (in add-policy/reference.md §6-snippet since the #469 split moved the executable text
# out of the compaction window), the snippet is EXTRACTED and EXECUTED against temp-HOME fixtures
# (no projects dir / projects-but-no-memory-dir / zero-hit / populated) under every shell
# present. The populated fixture carries adversarial near-misses — `type: feedback-loop`,
# `type: feedbackx`, `type: feedback` quoted in a note's BODY, a file with NO frontmatter whose
# body `---` could open a fake one, and MEMORY.md itself — so a loosened matcher fails the check
# instead of passing it. An unreadable memory file must reach stderr: a duplicate check that
# fails silently reports "no duplicates", which is the wrong direction to fail.) The live run
# reads BOTH files — every prose claim against SKILL.md, only the snippet against reference.md —
# and pins the seam the split created: SKILL.md must name §6-snippet AND say to run it (#469).
python3 feedback-loop/scripts/test/test-add-policy-routing.py --self-test
# Expected: OK: all 52 self-test cases passed
python3 feedback-loop/scripts/test/test-add-policy-routing.py
# Expected: OK: all 22 add-policy-routing checks passed.

# NOTE: three regions of add-policy/SKILL.md are pinned VERBATIM by these two suites — §6's
# preamble and its Supersede verdict (here), and §6's necessity-gate block (necessity-gate).
# Editing any of them, including a token-budget trim, FAILS CI by design: the failure names the
# constant to update, and the paired edit belongs in the same commit. Patterns were tried first
# and defeated four times (a presence check, a negation regex, a suffix anchor, and a file-wide
# noun scan); every pattern is a blocklist of the last wording tried, so the text is the pin.

# add-policy §6 conflict-check Edit bucket + Supersede exit regression (#303 — an explicit
# "change this existing entry" request is its own conflict-check outcome, distinct from
# Duplicate (strengthen) and Contradiction (refuse); guards against it collapsing back into
# either. #429 adds the exit path: every other verdict leaves the entry count flat, so the
# catalogue grew monotonically; Supersede absorbs the redundant entry and retires it in the
# SAME write, on the SAME confirmation, and a retired number is never reused.)
# #609 adds the never-fired exit beside Supersede — both choices (delete / narrow the
# firing condition) under the recommends-only ceiling, since rules/lint-catalogue.sh caps
# the framing but deliberately not the row count, leaving absorption as the only way out.
python3 feedback-loop/scripts/test/test-add-policy-conflict-edit.py --self-test
# Expected: OK: all 72 self-test cases passed
python3 feedback-loop/scripts/test/test-add-policy-conflict-edit.py
# Expected: OK: all 13 add-policy-conflict-edit checks passed.

# add-policy necessity-gate regression (#450 — before #450 the engine had an entry path and
# no "don't land this" verdict: only Contradiction stopped a write, and it stops it for
# disagreeing with an existing rule, so a rule that contradicts nothing and is simply
# unnecessary passed straight through. Pins the four questions each by its own content, the
# three outcomes, and the gate's ceiling: it recommends as the first option of the SAME
# 1-click confirmation, adds no second prompt, and never blocks a landing the user asked for
# explicitly. Also pins the distill boundary — artifact cost is the gate's question, reuse
# value stays distill's — without which the skill contradicts its own description.)
# #609 adds the narrowing clause: one occurrence scopes the condition to that occurrence's
# own situation, with NO occurrence counter — telemetry carries no failure-type label a
# threshold could be judged against, so a count reads stricter while judging looser.
python3 feedback-loop/scripts/test/test-add-policy-necessity-gate.py --self-test
# Expected: OK: all 50 self-test cases passed
python3 feedback-loop/scripts/test/test-add-policy-necessity-gate.py
# Expected: OK: all 10 add-policy-necessity-gate checks passed.

# add-policy §6 index+detail split regression (#340 — when the target landfill site
# already uses a thin index + per-entry detail-file shape, add-policy must match that
# shape (one index row + a linked detail file) instead of appending a new inline block,
# and must never invent this split on a site that doesn't already use it.)
python3 feedback-loop/scripts/test/test-add-policy-index-detail.py --self-test
# Expected: OK: all 34 self-test cases passed
python3 feedback-loop/scripts/test/test-add-policy-index-detail.py
# Expected: OK: all 11 add-policy-index-detail checks passed.

# add-policy memory queue review (#867 — §6-memory-contract called feedback memories a promotion
# queue, but it emptied only when a matching rule happened to be landed). Pins §6-queue-contract:
# read-only, reuses §6-snippet, keys items by path so a filename/`name:` mismatch is still one
# item, stderr-named paths stay 미확인, three verdicts each with 근거, no evidence -> no candidate,
# cross-project repeats flagged; #891 requires full coverage, stronger-rule preservation, exact
# delete comparison, and authoritative project ownership (never a lossy name guess).
# A colliding my-app/my/app fixture confirms listing is read-only; codex.md stays unsupported.
# EXECUTES §6-snippet on a
# `metadata:`-nested `type: feedback` in two projects plus an unreadable file and directory: each
# unreadable path must be NAMED on stderr and must not drop readable results (BWK awk aborts a
# `{} +` batch, which is why the snippet runs one awk per file).
python3 feedback-loop/scripts/test/test-add-policy-memory-queue.py --self-test
# Expected: OK: all 22 self-test cases passed
python3 feedback-loop/scripts/test/test-add-policy-memory-queue.py
# Expected: OK: all add-policy-memory-queue checks passed.

# Codex feedback-loop portability regression: retro falls back to current-conversation waste,
# distill continues confirmed proposals into Codex storage, and add-policy uses only safe Codex
# instruction/skill paths while leaving Claude-only hook enforcement unavailable.
python3 feedback-loop/scripts/test/test-codex-portability.py --self-test
# Expected: OK: all 8 Codex feedback-loop portability self-test cases passed
python3 feedback-loop/scripts/test/test-codex-portability.py
# Expected: OK: all 3 Codex feedback-loop portability contracts passed

# thinking-tools trigger-regression check (run after editing any SKILL.md description)
# Self-test the extractor:
python3 thinking-tools/scripts/test/check-trigger-regression.py --self-test
# Expected: OK: all 11 self-test cases passed
# Diff trigger sets between a base ref and the working tree (exit 1 = removals found):
python3 thinking-tools/scripts/test/check-trigger-regression.py origin/main
# A char-count check does NOT catch dropped triggers; ALWAYS run this when slimming
# descriptions. Removals are reported (not hard-gated) — reviewer decides if intentional.
# Restore any CLAUDE.md-mandated trigger (e.g. expert-panel "다양한 관점에서 평가해줘").

# thinking-tools AGENT trigger-regression check (#471 — routing-SSOT drift guard extended to
# the face the check above doesn't cover: thinking-tools/agents/*.md. thinking-facilitator.md
# has no `Trigger when user mentions:` block — its only structured trigger surface is an
# inline `(e.g., '구체화', '검사해줘', '반증해줘')` illustrative-example clause, so this
# extractor targets that shape instead of forcing the skill-level marker onto it.
python3 thinking-tools/scripts/test/check-agent-trigger-regression.py --self-test
# Expected: OK: all 5 self-test cases passed
python3 thinking-tools/scripts/test/check-agent-trigger-regression.py origin/main
# Removals are reported (not hard-gated) — reviewer decides if intentional.

# expert-panel mode-compose regression (#228) — verifies the SKILL.md's "modes
# compose silently" claim: every declared mode toggle (격리/요약 + citation grounding +
# Phase 2 inline path) is described and non-contradictory. Run after editing expert-panel
# mode/Phase structure or the Citation Contract. #663 moved the isolated-mode exchange-loop
# contract and the Expert Selection Guide out of the saturated SKILL.md body into
# reference.md; the pins followed. Those pins are whole-SECTION verbatim equality (heading to
# next heading), not per-clause anchors — three rounds of clause pins each closed the clauses
# named and each left the next neighbour green, so the live check count fell 24 -> 16 as
# eleven partial anchors folded into total ones. That drop was the fix, not a regression. The
# always-loaded SKILL.md sections are pinned the same way (the loaded body outranks an
# on-demand doc at runtime, so a corrupted locator defeats a correctly pinned contract), and
# each pinned section's neighbouring headings are pinned too — otherwise one inserted heading
# parks contradicting text just outside every pin. #750 then compacted the three loaded-body
# sections (Expert Selection Guide, Topic Conclusion, Isolated Execution) under Codex's 8,000-byte
# invoked-skill limit and re-pinned each whole; the long forms stay canonical in reference.md.
# #793 added the role contract (facilitator / Moderator / non-voting practitioner review) as a
# whole-section pin plus loaded-body checks for the neutral briefing, practitioners not spawned
# as agents, and no Moderator force-close. #768 added the opt-in 위임 실행 mode: a third required
# bullet, the compose line's `except 위임 vs 격리` exception (citation/inline combinations kept),
# and clause pins on reference.md § Delegated execution, judged against six mutations; the
# worker's Final Response Contract must also require an auditable 진행 기록 (independent-statement
# gists, non-voting practitioner review, a 0–2 rebuttal count with its stop reason). #793 then
# pinned the Moderator label to the actual mode in both templates, the reference.md transcript
# format, the delegated section and the worker (`진행자 종합` inline/delegated, `독립 최종 검토`
# isolated only), judged against six mutations: delegated transcripts had copied an inline-only label.
# A seventh mutation drops the worker's ban on a mode qualifier after the label: a 2026-10-12
# delegated run labeled correctly but appended "(inline 체크리스트 적용, …)".
python3 thinking-tools/scripts/test/test-mode-compose.py --self-test
# Expected: OK: all 183 self-test cases passed
python3 thinking-tools/scripts/test/test-mode-compose.py
# Expected: OK: all 65 mode-compose checks passed.
# (static check against the live SKILL.md)

# persona-pool selection guard (#418) — executes reference/personas.md's Selection Rule
# against the live tag table: Latin tags must be word-start-safe (raw substring matching
# had `ui` hitting "build", `db` hitting "feedback", `doc` hitting "docker"), no
# single-character Hangul tags, fixture topics select the expected personas, and the
# 5-entry ceiling / 3-expert floor hold. Also guards the shared input (#423): both consuming
# skills must run the rule on the user's original topic text, never on the model-authored
# Steelman. Run after editing the pool's tag list or either skill's Selection Rule wording.
python3 thinking-tools/scripts/test/test-persona-selection.py --self-test
# Expected: OK: all 17 test-persona-selection self-test cases passed
python3 thinking-tools/scripts/test/test-persona-selection.py
# Expected: OK: all persona-selection checks passed (10 pool entries, 7 topic fixtures, ...)

# doc-polish Layer 4 gate false-positive regression (#705) — reference.md's Gate table is
# prose an LLM follows, not code, so this executes the three narrowed rules (path needs a
# file extension with a letter in it — not a bare decimal like a version number — or a known
# top-level dir prefix; SHA needs a non-decimal hex letter, matched on hex-digit boundaries so
# a Korean particle attached with no space still counts; a status assertion needs a companion
# #N/path/backticked name in the same SENTENCE, not clause — a Korean run-on joining two
# clauses with ~는데/~지만 and no terminal punctuation is still one sentence about one topic)
# against #705's real false positives ("read/write 권한", a bare 7-digit number, "알려진
# 버그는 없음", a version number like "v1.2/v2.0") and its real true positives, and pins the
# wording that encodes each rule plus the verdict rule added beside the SHA row: `git log`
# actually running and answering "not there" (rebased away / never existed) is 어긋남, same as
# any other mismatch — only a `gh` auth/network failure, or `git log` on a SHALLOW/PARTIAL
# clone (`git rev-parse --is-shallow-repository`), is 저장소로 확인 불가 — a shallow clone's
# `fatal: bad revision` can mean "outside this partial history," not "never existed." Runs a
# real `git log` against a nonexistent SHA on a full clone AND a real depth-1 `git clone` that
# genuinely can't resolve an old-but-valid commit, to prove both premises rather than only
# pinning their wording.
python3 thinking-tools/scripts/test/test-doc-polish-gate.py --self-test
# Expected: OK: all 30 test-doc-polish-gate self-test cases passed
python3 thinking-tools/scripts/test/test-doc-polish-gate.py
# Expected: OK: all 30 doc-polish-gate checks passed against the live reference.md

# adversarial-review Judge Rubric anchor pins (#610/#663) — the 0-10 anchor TABLE lives in the
# loaded SKILL.md body, where the Judge scores: a table behind an on-demand pointer is a scale
# nothing forces the Judge to read, so #610 would read as closed while the scale stayed
# unanchored. reference/patterns.md holds the framing the table cannot state on its own, and
# that framing needs its own guard — inverting "the defense" into "the attack" flips the polarity
# of every anchor row while all five row pins still match verbatim. Also pinned: the "anchors are
# not a measurement" caveat beside the arbitrary 50% start, and the body's BINDING read-and-apply
# pointer — by section name, since patterns.md is cited five other times and a path-only check
# survives the pointer's deletion. Room for the inline table came from relocating rationale to
# reference/rationale.md. Pins are whole-BLOCK verbatim equality, not per-clause anchors: the
# Judge Rubric block and § Survival Score in the body, every ## section in rationale.md, plus
# rationale.md's heading SET and patterns.md's anchors->delta-mapping adjacency, so a newly
# inserted heading cannot park contradicting text just outside every pin. Two blocks in
# SKILL.md therefore cannot be reworded without editing the matching constant in the same
# commit — a red there is the guard working, not a broken test. Run after editing the Judge
# Rubric, the anchor table, Survival Score, or any reference/rationale.md paragraph.
python3 thinking-tools/scripts/test/test-judge-rubric-anchors.py --self-test
# Expected: OK: all 37 judge-rubric-anchor self-test cases passed
python3 thinking-tools/scripts/test/test-judge-rubric-anchors.py
# Expected: OK: Judge Rubric anchors, the not-a-measurement caveat, and the binding pointer are all pinned

# session-start onboarding hook regression (#117) — first-run discoverability hint
# hosted in thinking-tools SessionStart (vault-independent entry plugin; C-2 forbids a
# 4th "welcome" plugin). Verifies 3-session grace, kill switch, corrupt-counter recovery,
# and valid systemMessage JSON. State = single integer file under CLAUDE_CONFIG_DIR.
bash thinking-tools/scripts/test/test-session-start-welcome.sh
# Expected: OK: all session-start-welcome cases passed

# next-goal 후보 풀 훅 회귀 (#517) — 두 실패가 프로덕션에서 조용하다.
# (1) matcher가 안 맞기 시작하는 것: 플러그인 스킬은 `plugin:skill`, 머신 스킬은 bare로
#     도착한다. 이 훅은 bare 키로 된 머신 훅에서 이식됐고, #406이 그 키를 그대로 옮기면
#     "영영 발화하지 않는다"고 기록했다 — 발화 안 하는 훅은 할 말 없는 훅과 구분되지 않는다.
# (2) 백로그 조회 실패가 빈 백로그로 읽히는 것: "열린 이슈 0개"와 "조회 못 함"은 정반대
#     판단으로 이어지는데 한 칸에 합치면 gh 부재가 정리된 백로그로 읽힌다(#443·#447 클래스).
# gh를 PATH에 스텁으로 깔아 네트워크 없이 결정적으로 돈다. 페이로드가 판정문(임팩트 바닥 등)을
# 싣지 않는지도 함께 핀 — 판정은 SKILL.md 소유고 양쪽에 두면 경계를 가로지른 중복이다.
bash thinking-tools/scripts/test/test-next-goal-hook.sh
# #880: 열린 PR 연결 표시(`← PR #M 진행 중`)와 PR 조회 실패 시 `PR 연결 조회 못 함`(미확인) 줄을 핀한다.
# Expected: OK: all 28 next-goal-hook cases passed

# next-candidate.py chain_depth()/top_areas() unit tests (#521) — the hook test above only
# exercises these through single-commit e2e fixtures; this asserts the edges directly:
# zero commits, a bare root file's `·`-prefixed area, and multi-area branching (including a
# commit whose changed files span more than one area).
python3 thinking-tools/scripts/test/test-next-candidate.py
# Expected: OK: all 11 test-next-candidate checks passed

# seed-relations.py 회귀 (#780) — Seed 간 엣지(parent/refines/depends_on/children)를 읽는 결정론
# 스크립트. 같은 레포 부모 1 + 자식 2의 tree 출력(refines 대응·PARENT-ITEM), `-vN` 해석(foo.yaml →
# foo-v2.yaml), 불일치 3종 + 없는 id를 가리키는 refines, gh 실패 시 FAILED 줄(빈 결과 아님),
# depends_on 같은 레포·다른 레포(`확인 못 함`), origin이 ssh 별칭·대소문자 다른 좌표일 때의 자기 레포 판정,
# 다른 레포 줄의 `링크만` 표시, 이전 세대 파일을 지목했을 때의 NOTE 줄을 픽스처로 핀한다. 다른 레포 읽기는 GH_BIN shim으로
# 네트워크 없이 돈다. 스크립트는 읽기 전용이며 생애주기는 기록대로 표시하고 실제 충족 여부를 추정하지 않는다(#814).
# #792: tree의 SOURCE/TRACKING/LINK·부모 출발 ITEM 대응, check의 UNRECORDED(종료 코드 불변), walk의
# 관계 종류·깊이·경로, -vN, DUP과 같은 종류 엣지 순환(CYCLE), 깊이·개수 상한 STOP, 없는 파일,
# 다른 레포 실패·미확장, 텍스트↔JSON 일치, walk id·fingerprint 변화를 함께 핀한다.
# 식별자 규약(thinking-tools/reference/identifiers.md): 픽스처는 constraint-N/acceptance-N, tree는
# `<slug>/<id> · <설명>`으로 보여 주고, 옛 c<N>/ac<N> Seed도 그대로 tree/check/walk되며 check는 종료 코드를
# 바꾸지 않는 LEGACY 줄·id 형식 차이 MISMATCH의 seed-id-migrate.py 힌트·중복 id MISMATCH를 낸다.
# #885: 항목 단위 depends_on·교착 MISMATCH·PREDECESSOR 레코드(tree REQUIRES 행 포함)를 검증한다.
# #896: index의 Seed별 항목이 metadata/read --json과 필드 단위로 같고, 읽지 못한 Seed는 errors에 남으며
# 엣지 끝점이 indexed/error/unindexed/notfound/external로 구분되고(저장소 밖 경로는 notfound),
# `target:`과 `success_criteria:`를 함께 갖지 않은 YAML(예: docker bake)은 건너뛰되 `skill:` 없는 Seed는 색인하고, 저장소 밖을 가리키는 심볼릭 링크 Seed는
# errors에 남기는지 검증한다(#915).
# #919: `index --json --full`의 스키마(`seed-index-full/1`, Seed별 키·타입, acceptance 충족·withdrawn/held 표시, replaces/transfers/provenance 엣지 끝점 분류)와
# 일반 `index --json` 출력 불변을, #910: tree의 PROVENANCE 줄을 검증한다.
# #907: `refines`에 acceptance id가 없는 parent 연결은 tree에서 CHILD가 아닌 REFERENCE 행으로 나오고,
# check는 자식 연결만 부모 `children`에 있어야 하며 참조 연결이 `children`에 있으면 양쪽에서 MISMATCH로 알려 준다.
python3 thinking-tools/scripts/test/test-seed-relations.py
# Expected: OK: all 36 test-seed-relations checks passed

# Seed 생애주기 (#814): 전이·완료 근거·철회 원문·고정 출처·부분 영향·소비자 후보 자격.
# 임시 Git 픽스처로 검증하며 사용자 승인의 진위나 LLM 준수는 별도 실행 근거가 필요하다.
python3 thinking-tools/scripts/test/test-seed-lifecycle.py
# Expected: OK: all 47 Seed lifecycle regression fixtures passed

# seed-id-migrate.py 회귀 — 옛 c<N>/ac<N> id를 constraint-<N>/acceptance-<N>로 바꾸는 유일한 경로.
# 생애주기·구조화된 참조가 있는 파일은 부분 이름 변경을 거부하며 구형 ID 그대로 읽을 수 있다.
# 이름 붙인 Seed와 로컬 자식의 refines를 함께 고치고(dry-run 기본, --apply로 기록), 쓰기 전에 재파싱으로
# 내용 보존·refines 해석을 검증한다. 번호 재사용·해석 안 되는 refines·중복 id·되돌아 가리키지 않는 자식은
# 아무것도 쓰지 않고 거부하고, 중간에 끊긴 실행(부모만/자식만 기록)은 재실행으로 수렴하며, 다른 레포
# 부모/자식은 FOLLOW-UP 줄만 내고 쓰지 않는다. 주석·따옴표·블록 스칼라·CRLF 보존과 REF 후보 스캔도 핀한다.
python3 thinking-tools/scripts/test/test-seed-id-migrate.py
# Expected: OK: all 15 test-seed-id-migrate checks passed

# next-goal-render.py 회귀 (#792) — next-goal의 판단 JSON에서 NEXT/FROM/SKIPPED(+Seed가 있으면 TRACE)를
# 렌더한다. FROM의 엣지 경로와 TRACE의 방문·실패 수는 JSON이 아니라 다시 돌린 walk에서 나오고, walk가
# 방문하지 않은 via·다른 레포 Seed pick·착수 불가 pick은 거부, walk 이후 Seed가 바뀌면 `근거 변경됨`,
# Seed 경로 인계 누락은 무후보와 다른 줄로 나오는지 픽스처로 핀한다. 네트워크 없음(GH_BIN 무효 경로).
python3 thinking-tools/scripts/test/test-next-goal-render.py
# #826: no-pick scoped absence vs unevaluated scope vs missing handoff; unavailable backlog
# survives handoff none/missing; STOP assertions match actual walker targets and causes.
# #861: --runtime claude uses one closed 80-column CJK-aware frame, content labels and compact
# healthy TRACE with actual edges. Every selected id keeps its description, including >2 targets;
# FROM names their affiliation once. Plain/default Codex, wrapping, sparse scope, warnings and
# identical refusals stay covered; seed-board mod tests also accept boxed success output.
# Expected: OK: all test-next-goal-render checks passed

# Seed board Mods (#815) — CI의 seed-board-mods job이 Claude Code CLI 2.1.296으로 고정해 같은 두 명령을
# 돌린다. 모델 호출·인증 없음. test는 실패한 `expect`를 실패로 집계해 exit 1로 끝난다(2026-10-12 로컬 재현).
claude plugin validate thinking-tools/mods/seed-board
# Expected: ✔ Validation passed with warnings
claude plugin test thinking-tools/mods/seed-board
# Expected: Ran N tests across N files. [...]

# Shell hook syntax check
# Checks each vault-bridge hook separately and rejects a broken second shell file.
python3 scripts/test/test-shell-hook-syntax.py
# Expected: OK: shell hook syntax and second-file regression passed
bash -n thinking-tools/hooks/session-start-welcome.sh   # #117 first-run onboarding hint
bash -n thinking-tools/hooks/next-goal-context.sh   # #517 candidate-pool injection
bash -n feedback-loop/scripts/event-logger.sh
bash -n feedback-loop/scripts/retro-telemetry.sh   # #294 retro stamp/emit helper
bash -n scripts/rules-checklist-hook.sh   # #216 work-rules task-end reminder hook
uv run --no-project python3 scripts/test/test-rules-checklist-hook.py
# Checks marketplace reminders and silent clean/unrelated changes with real hook JSON.
bash -n scripts/subagent-git-guard.sh     # #209 subagent git side-effect deny hook
bash -n scripts/no-pyyaml-guard.sh        # #259 no-PyYAML guard (add-policy dogfood + rule_fire emitter)
bash -n scripts/worktree-isolation-guard.sh  # #594 P1 self-isolation warn hook

# parse_created_date unit test (audit-validate Phase 2 helper)
python3 obsidian-vault-manager/scripts/test/test-parse-created-date.py
# Expected: OK: all 13 cases passed

# git activity summary unit test
python3 obsidian-vault-manager/scripts/test/test-git-activity.py
# Expected: OK: all 18 cases passed

# E2 auto-fix tag inference regression (#127) + E3 권장 파일명 keeps the slug (#761)
python3 obsidian-vault-manager/scripts/test/audit-validate.py --infer-self-test
# Expected: OK: all 6 infer-tags cases + E2 auto-fix simulation + 4 E3 suggestion cases passed

# infer-tags batch-mode regression (#152, shell-level — complements --infer-self-test:
# covers multi-path/stdin array shape, partial-failure exit codes, and the security
# hard-fail for traversal / out-of-vault paths that the Python reference impl can't reach)
bash obsidian-vault-manager/scripts/test/test-infer-tags-batch.sh
# Expected: OK: all infer-tags batch cases passed

# E9 vocabulary pairs unit test + ovm-primitives↔audit-validate parser parity gate (#165); also
# pins that detect-vocabulary's copy of the frontmatter parser agrees with scan-frontmatter's on
# trailing comments and null.
python3 obsidian-vault-manager/scripts/test/test-vocabulary-pairs.py
# Expected: OK: all cases passed

# notes/ filename convention parity gate (#531): audit-validate.py's filename_conforms()
# (report-time E3) and vault-bridge/hooks/pre-write-guard.sh's notes/ pattern (write-time)
# must agree on the same filename set, e.g. a bare YYYY-MM- date under notes/.
python3 obsidian-vault-manager/scripts/test/test-notes-filename-consistency.py
# Expected: OK: all cases passed

# E5 orphan connection-candidate ranking regression (#495) — pins the rarity-weighted
# score (score(P,Q) = Sum 1/log(1+df(t)), E9a-style vault-wide df aggregation) ranking a
# rare-tag match above a common-tag-only match, the top-N cap, and the E5_MIN_CANDIDATE_SCORE
# floor collapsing an all-common-tag pool to candidates:[] instead of force-filling top-3.
python3 obsidian-vault-manager/scripts/test/test-e5-candidate-ranking.py
# Expected: OK: all cases passed

# E5 orphan connection-candidate PRODUCTION primitive parity gate (#619): before this,
# the rarity-weighted score above shipped only inside audit-validate.py's reference
# oracle (test-e5-candidate-ranking.py, still oracle-only), with no primitive backing
# it in production — CLASSIFY had nothing to call and had to hand-execute the scoring
# itself. Drives `ovm-primitives.sh e5-candidates` via subprocess and asserts it agrees
# with the oracle exactly (case-sensitive tags, floor_gated, top-3 tie-break), plus the
# `_index.md` exclusion guard.
python3 obsidian-vault-manager/scripts/test/test-e5-candidates-primitive.py
# Expected: OK: all cases passed

# `ovm-primitives.sh metrics` concurrency + error-contract regression (#670): before this,
# the metrics sidecar was keyed only by a hash of the vault path, so two concurrent
# `/audit` runs against the same vault clobbered each other's start/stop/report data. The
# fix threads an explicit per-run token through start -> stop -> report. Pins same-vault
# concurrent starts getting distinct tokens and non-clobbering files, `stop`/`report`
# without a token as a clear exit-1 error, and an unknown token read as "no session" (not
# an empty one).
python3 obsidian-vault-manager/scripts/test/test-metrics-primitive.py
# Expected: OK: all cases passed

# `--path`-scoped scan-frontmatter/scan-filename path-basis regression (#619 follow-up,
# #631): before this, `cmd_scan_frontmatter`/`cmd_scan_filename` keyed `path` relative to
# the `<dir>` argument they were called with, so a `--path notes` scoped call (argument =
# `$VAULT_ROOT/notes`) emitted bare `x.md` instead of `notes/x.md` — a different basis than
# `e5-candidates`, which #619 already made unconditionally `$VAULT_ROOT`-relative. CLASSIFY
# joins an orphan's `frontmatter_records` entry against `e5_candidates` by `path`; the
# mismatched basis meant that join always missed under `--path` scope, so a real orphan
# with a real shared-tag candidate reported "연결 후보 없음". Both primitives now key `path`
# `$VAULT_ROOT`-relative regardless of scope.
python3 obsidian-vault-manager/scripts/test/test-scan-scoped-path-basis.py
# Expected: OK: all cases passed

# audit-state `stats`/`status` op + `list-dirty-since` untracked-file regression (#619):
# before this, no `audit-state` op answered the skill's documented `status` flag
# (any call errored "unknown audit-state op"), and `list-dirty-since` only walked its
# own sidecar `paths` dict — a file the sidecar had never recorded could not surface
# under any reason, so "untracked" was documented but structurally unreachable. Both
# ops now walk the live vault; `status` is accepted as an alias for `stats`.
python3 obsidian-vault-manager/scripts/test/test-audit-state-stats-and-untracked.py
# Expected: OK: all cases passed

# E12 wiki self-audit staleness scoping unit test (#330, #494) — pins detect_stale_wiki's
# wiki-only + type:wiki scope and the strict-> staleness boundary, and pins that a
# missing/unparseable `verified:` is skipped by detect_stale_wiki but surfaced instead by
# detect_unverifiable_wiki (E12_wiki_unverified) — never silently dropped. Complements the
# DoD end-to-end (which only counts seeded/fp). E12b cross-page contradiction is the
# deferred --deep path, not tested here.
python3 obsidian-vault-manager/scripts/test/test-wiki-self-audit.py
# Expected: OK: all cases passed

# manifest-summary.py regression (#468, mirrors #460's retired e8-candidates.py pattern) —
# audit/SKILL.md used to `cat` the raw .vault-bridge/manifest.json (100+ KB on a real vault),
# silently truncated to a 2 KB harness preview before the model ever saw it. Runs the filter
# script against real temp fixtures (missing/unparseable/missing-field/valid), then statically
# greps the live audit/SKILL.md call site to pin that it never regresses back to a raw `cat`.
# #663 moved audit's copy of that rationale into reference/vault-audit-rules.md -> "Reading the
# manifest"; the pins followed, and the self-test corrupts the canonical text there to prove they
# still FAIL. #645 split the wiki half out to vault-bridge/scripts/test/test-manifest-wiki-match.py
# when /wiki's deployment unit moved — the two halves shared only helpers, never a contract.

# E12c wiki near-duplicate scoping/matching unit test (#698, #645 F1 follow-up) —
# pins detect_wiki_near_dup's exact-tags-match + title-token-overlap rule (same
# tags, e.g. defuddle.md vs defuddle-cli.md), numeric-only filename segments
# carrying no title signal, case-insensitive comparison, the wiki/+type:wiki
# scope guard shared with E12a/companion, and that a pair is reported exactly
# once (sorted, never both orders). Deliberately manifest-free — reuses only
# `fm_records` (path + frontmatter), never calls vault-bridge's
# manifest-wiki-match.py, so E12 stays self-contained inside OVM. Complements
# the DoD end-to-end (1 seeded pair, fp_on_clean == 0).
python3 obsidian-vault-manager/scripts/test/test-wiki-near-dup.py
# Expected: OK: all cases passed
python3 obsidian-vault-manager/scripts/test/test-manifest-reads.py --self-test
# Expected: OK: all 17 self-test cases passed
python3 obsidian-vault-manager/scripts/test/test-manifest-reads.py
# Expected: OK: all manifest-read checks passed

# obsidian-vault-manager trigger-regression check (#471 — routing-SSOT drift guard extended
# to a previously-unguarded face: obsidian-vault-manager/skills/*/SKILL.md +
# obsidian-vault-manager/agents/*.md, one script for both since the issue's face table lists
# them as a single 5+2-item row). Reuses the vault-bridge KR/EN-triggers extractor where a
# file has that label (wiki/SKILL.md); audit/base/vault-file-organizer carry no structured
# trigger list at all and correctly extract an empty set rather than a false regression.
python3 obsidian-vault-manager/scripts/test/check-trigger-regression.py --self-test
# Expected: OK: all 7 self-test cases passed
python3 obsidian-vault-manager/scripts/test/check-trigger-regression.py origin/main
# Removals are reported (not hard-gated) — reviewer decides if intentional.

# audit-state corrupt-input handling (#443) — parse failure and shape mismatch take the
# SAME path: exit 3, original copied to `audit-state.json.corrupt-<ISO8601>`, the state
# file itself untouched, no `.bak` rotation. The two-ops case is the single-slot `.bak`
# regression guard (the old fallback wrote an empty state and the 2nd write erased the
# original). A healthy state file is the FP guard: exit 0, no sidecar.
python3 obsidian-vault-manager/scripts/test/test-audit-state-corrupt.py
# Expected: OK: all cases passed

# wikilink-masking regression: wikilinks in code are not links (#434, originally the E4
# false-positive story — 27/82 findings (33%) on a 158-note vault were already-backticked
# syntax examples; #482 removed E4 itself, but E5 orphan detection reads the same masked
# inbound-link index, so the masking accuracy this test guards still matters). Drives BOTH
# extractors (ovm-primitives.sh extract-wikilinks via subprocess + audit-validate.py
# collect in-process, the #165 parity pattern) over one fixture, asserts the extracted
# set is EXACTLY the real prose links, and unit-tests mask_code's fence/inline edges.
python3 obsidian-vault-manager/scripts/test/test-wikilink-code-masking.py
# Expected: OK: all cases passed

# audit/SKILL.md vault-root wiring (#619, following #613/#616) — Phase 1 SCAN used to
# hardcode ~/vault for scan-frontmatter/scan-filename/find regardless of
# VAULT_BRIDGE_VAULT_ROOT/VAULT_BRIDGE_VAULT_PATH (the #613 symptom, still reachable
# end-to-end through the skill even after ovm-primitives.sh itself was fixed), and the
# documented --path flag was inert. Pins the SKILL.md wiring (Step 1 resolves $VAULT_ROOT,
# Steps 5-6 use --path-scoped $scan_dir, the link index/E9 check stay vault-wide by design)
# plus the functional --path-scoping behavior against ovm-primitives.sh directly. #673 upgraded
# Step 1's own pin from a loose substring check to whole-step verbatim + neighbour-identity
# (same architecture as test-manifest-reads.py's `_SKILL_STEP8`) — self-tested by mutation
# fixtures (prose collapse, adjacent-heading wedge) in --self-test.
python3 obsidian-vault-manager/scripts/test/test-audit-vault-root-wiring.py --self-test
# Expected: OK: all 4 self-test cases passed
python3 obsidian-vault-manager/scripts/test/test-audit-vault-root-wiring.py
# Expected: OK: all 3 audit-vault-root-wiring cases passed

# audit/fix.md Phase 4 Step 1 (AskUserQuestion template; moved out of audit/SKILL.md for #750, which
# keeps a fail-closed Phase 4 gate that is pinned here too) + reference/vault-audit-rules.md's
# Auto-fix eligibility table (#673, following #663's manifest-read pin architecture) — f8087d1
# folded #625 nit2's $VAULT_ROOT snippet (pinned above) and #591's provenance example line into
# audit/SKILL.md, plus a provenance-not-auto-fillable rationale sentence into
# vault-audit-rules.md, with no self-test pin on either. Both are pinned whole-section verbatim
# plus neighbour-anchor identity, so a reword of "not auto-fillable" into "infer it like tags"
# or a sibling heading wedged just outside either pinned slice fails loud instead of silent.
python3 obsidian-vault-manager/scripts/test/test-audit-provenance-autofix-pin.py --self-test
# Expected: OK: all 18 self-test cases passed
python3 obsidian-vault-manager/scripts/test/test-audit-provenance-autofix-pin.py
# Expected: OK: all provenance-autofix checks passed

# audit Phase 1 SCAN preview budget + wikilink batching (#614). SCAN used to pipe the raw
# frontmatter/filename scans (175 KB + 116 KB on a 528-file vault) straight at the model,
# where the harness cuts Bash output to a ~2 KB preview — every E1/E2/E3/E5/E6/E10/E11/E12
# judgment read truncated source data with NO signal it had been cut, so a mostly-invisible
# vault reads as a nearly-clean one (same failure class as #468/#460's manifest `cat`, at a
# worse scale). Pins that the scan-summary.py bundle fits the preview whole, that a cap
# which bites always emits `omitted: N` (a cut is never silent), that Step 7 extracts
# wikilinks in ONE batch process instead of one per file (528 round trips / ~110s → 0.14s,
# the #152 infer-tags batching applied to the last per-file loop), and that the surviving
# defect records still reproduce the fixture's seeded per-type counts. Case 6 holds the byte
# budget WITH `--schema` (three schemas, long names/values): a count cap alone let one schema
# push the line past 2 KB; the default line now stays within `--max-bytes` (2000), keeps every
# `count`, accounts for each lost record in `omitted`, flags `budget.trimmed`, and an explicit
# `--max-per-type` (the file re-run) stays unbudgeted.
python3 obsidian-vault-manager/scripts/test/test-scan-summary-budget.py
# Expected: OK: all 6 scan-summary budget/batching cases passed

# The rules half of the same fix, fixture-free (#614): which predicate fires on what,
# which fields survive the reduction, that a cut always announces itself, and that a file
# the scan could not READ becomes its own `unreadable` bucket instead of a Critical E1 for
# frontmatter nobody examined. Hand-built records, so it pins the RULES rather than
# whatever gen-fixture.sh happens to seed — the budget test above covers the scale side.
# Also pins the E12 near-dup optimization against the naive all-pairs scan (same records, order,
# exact total for several caps) and fit_budget's trim/accounting rules.
python3 obsidian-vault-manager/scripts/scan-summary.py --self-test
# Expected: OK: all N scan-summary self-test cases passed

# audit E13 `custom_schema_violation` end to end (#764). A vault declares its own note schema in
# `<vault>/.vault-schema.json` (`when` / `required` / `enum`); before this, audit could not check
# vault-specific frontmatter contracts, so a note missing `track:` or carrying an off-list `status:`
# passed every scan. Drives the REAL Steps 5-7b pipeline (ovm-primitives scan-frontmatter/
# scan-filename/extract-wikilinks-batch -> scan-summary.py --schema) over a temp vault and pins:
# no schema file = byte-identical output with no E13 key; conforming notes = count 0; absent or
# empty required field -> `missing`; out-of-enum value -> `invalid`; non-matching notes never
# reported; an unusable schema = `computed: false` + reason (exit 0, never a silent zero); and
# audit/SKILL.md Step 7b passes `--schema "$VAULT_ROOT/.vault-schema.json"`. Case g drives the
# scanner's comment/null contract through that same pipeline: `tags: [x] # c` still matches `when`,
# `track: null`/`~`/`track: # note` are missing, `status: 완료 # done` is not an invalid enum value,
# while a quoted "null" and a `#` inside quotes or glued to a word (`C#`) stay data.
python3 obsidian-vault-manager/scripts/test/test-audit-custom-schema.py
# Expected: OK: all 22 custom-schema cases passed

# #762: Bun's built-in YAML parser, four custom view membership fixtures and unchanged
# built-ins. This oracle covers only the example expressions; it is not the Obsidian engine.
bun test obsidian-vault-manager/scripts/test/test-base-custom-views.test.ts
# Also test the source skill's question/confirmation paths and generated plans, then query
# generated bases in the explicitly authorized vault with Obsidian base:query. Record the
# app version, actual rows/order, content hashes and test-file cleanup; report visual rendering
# separately. Never claim source-plan tests loaded the installed plugin cache.

# audit DoD 측정 (mechanical reference impl). Folded into ONE registered command
# (#660) — check-test-exitcode.py runs each registered command in its own `bash -c`,
# so shell state (e.g. a per-run `mktemp -d`) does not survive across separate lines.
# That used to force a FIXED shared fixture path (/tmp/ovm-fixture-audit-recheck),
# which meant two worktrees running this gate concurrently would create/delete each
# other's fixture mid-run — surfacing as "seeded_detected drift: all detectors 0",
# which reads like a real regression but was just fixture contention. The wrapper
# owns a private mktemp -d fixture dir (trap-cleaned) and splits failure messages:
# a broken fixture build reports "FIXTURE ERROR: ..." (exit 2), distinct from an
# actual DoD invariant failure, which is assert-dod.py's own verdict/exit code.
# The wrapper ends by asserting the date-independent DoD invariants (#175 — the CI
# `audit-dod` job runs this exact gate; `--dod` itself always exits 0, assert-dod.py
# turns it into a real gate). Keep `# Expected:` on the line DIRECTLY after the
# command — extract_command_expected_pairs only looks at i+1, so a comment wedged
# between them silently demotes this to an unchecked-stdout command (#578).
bash obsidian-vault-manager/scripts/test/run-audit-dod.sh
# Expected: OK: audit DoD invariants hold (...)
# Expected (G8+) — the values assert-dod.py enforces:
#   dod.seeded_detected = {E1:5, E2:5, E3:5, E5:6, E6:5, E9:2, E10:5, E11:5, E12:5,
#     E12_wiki_unverified:2, E12_wiki_near_dup:1}
#     (E2 has 5: base only — the 5 status-missing seeds went away with the status
#      machine (#480), since a note with no `status:` now conforms; E5 has 6: 5 orphans
#      sharing only the vault-wide `note` tag (candidates:[] under the #495 rarity-weighted
#      floor — see dod.e5_with_candidates below) + 1 empty-tags graceful orphan; E6=stale_inbox
#      (E7/E8 retired with the B-layer
#      promotion gate, v5 §5/§6, #480 — no manifest patch step, no promotion seeds);
#      E9 has 2: vault-level vocabulary pairs (E9a api/apis singular-plural +
#      E9b sourceUrl/source_url camel/snake), path-less findings, P2/no-autofix,
#      counted per pair, FP-guarded by both forms appearing in >=3 files;
#      E10=misplaced_file (type:session in notes/); E11=unstructured_path
#      (2 root-direct + 3 in 20_Projects/), root _index.md exempt;
#      E12 has 5: wiki/ pages with verified:2020 > STALE_WIKI_DAYS (90) — the
#      DETERMINISTIC half of the wiki self-audit rule; cross-page semantic
#      contradiction (E12b) is the deferred --deep LLM path, not seeded;
#      E12_wiki_unverified has 2 (#494): wiki/ pages whose `verified:` is missing
#      or unparseable — a case detect_stale_wiki cannot compute staleness for and
#      used to skip forever; now surfaced as its own finding instead;
#      E12_wiki_near_dup has 1 (#698, #645 F1): a pair of wiki/ pages sharing the
#      exact same tags + an overlapping title token — deterministic, manifest-free,
#      never calls vault-bridge's manifest-wiki-match.py)
#   dod.fp_on_clean per type = 0   (incl. E9/E10/E11/E12/E12_wiki_unverified/
#     E12_wiki_near_dup; root _index.md exercises E11 exempt guard; 2 fresh wiki
#     pages stamped with the run date, each under a distinct tag, exercise E12
#     fp=0 for staleness AND near-dup)
#   dod.findings_missing_priority = 0
#   dod.priority_mismatches = []
#   dod.e3_with_suggestion >= 5    (E3 권장 파일명 present); dod.e5_with_candidates == 0
#     (#495 — the fixture's 5 tag-bearing orphans all connect only through the vault-wide
#      `note` tag, which no longer clears E5_MIN_CANDIDATE_SCORE alone; candidate-ranking
#      + the floor's non-empty branch are unit-tested directly by
#      test-e5-candidate-ranking.py, not by this fixture)
#   dod.e2_tags_missing = 10; dod.e2_with_inferred_tags = 10   (#127 — every E2
#     tags-missing finding carries a deterministic inferred tag proposal)
# Note: dod.priority_counts is informational only (P1 includes existing
# fixture sources captures with old created: dates, varies by run date).
```

## Paired Codex close-loop batch

This is intentionally outside the standalone `## Validation` runner: it requires the separately
checked-out `local-harness` source. It bundles source contracts, temporary HOME install, and fresh
Codex-session prompt discovery without touching real user configuration. Runtime invocation stays
the separately authorized smoke below.

```bash
LOCAL_HARNESS_DIR=../local-harness bash scripts/test-codex-close-loop.sh
# Expected: PASS: Codex close-loop source, install, and discovery checks
```

## Codex runtime smoke check

Run this manual check after a portability change. It refreshes only the local Codex plugin cache;
use new ephemeral read-only sessions for the representative supported paths that session-close
depends on.

```bash
codex plugin remove thinking-tools@Lyainc-claude-kit
codex plugin remove obsidian-vault-manager@Lyainc-claude-kit
codex plugin remove vault-bridge@Lyainc-claude-kit
codex plugin remove feedback-loop@Lyainc-claude-kit
codex plugin add thinking-tools@Lyainc-claude-kit
codex plugin add obsidian-vault-manager@Lyainc-claude-kit
codex plugin add vault-bridge@Lyainc-claude-kit
codex plugin add feedback-loop@Lyainc-claude-kit

codex exec --ephemeral --sandbox read-only -C "$PWD" \
  'Use installed thinking-tools next-goal. Return exactly NEXT, FROM, SKIPPED, GOAL in Korean; no /goal fence, writes, or network.'
codex exec --json --ephemeral --sandbox read-only -C "$PWD" \
  '$thinking-tools:next-goal Do not run tools. Return exactly NEXT, FROM, SKIPPED, GOAL in Korean; no /goal fence, writes, or network.' \
  </dev/null | grep -c -e '"type":"turn.completed"' -e 'exceeded the main prompt context limit'
codex exec --ephemeral --sandbox read-only -C "$PWD" \
  'Use installed thinking-tools issue-raise. Do not inspect files or call tools. Do not create/write/network. Reply with exactly one Korean sentence: the normal user approval required immediately before gh issue create.'
codex exec --ephemeral --sandbox read-only -C "$PWD" \
  'Use installed feedback-loop retro. Treat this as the conversation to inspect: pytest failed three times with the same ImportError before the import was fixed; a review took two rounds. Do not create issues, write, or use network; stop where you would ask for confirmation. Answer in Korean.'
codex exec --ephemeral --sandbox read-only -C "$PWD" \
  'Use installed feedback-loop distill. Treat this as a proposal I already confirmed: "Before rebasing a branch whose PR another session may have touched, fetch and diff origin/main for the same files first." Continue as the skill says for Codex through add-policy up to its one-click confirmation; show the classification, exact target path, and exact diff. Do not write or use network. Answer in Korean.'
runtime_home="$(mktemp -d)"
trap 'rm -rf "$runtime_home"' EXIT
HOME="$runtime_home" ../local-harness/home/bootstrap.sh --target codex
mkdir -p "$runtime_home/.codex"
HOME="$runtime_home" CODEX_HOME="$runtime_home/.codex" codex debug prompt-input \
  'session-close discovery probe'
HOME="$runtime_home" CODEX_HOME="$runtime_home/.codex" codex exec --ephemeral --sandbox read-only \
  -C ../local-harness \
  'Use installed session-close. Apply only its Codex adapter to a hypothetical stage ① sweep with one qualifies:true worktree, one qualifies:true plain branch, and one remote_status:fetch-failed row. Return the owner-confirmed safe actions plus NEXT, FROM, SKIPPED, GOAL. Do not write or use network.'
```

The next-goal response must contain a plain `GOAL` field and no `/goal` fence: `codex exec` is a
surface without `/goal`, where the skill keeps the plain paragraph. The first probe
lets the model `cat` SKILL.md itself, so it never exercises the explicit `$skill` path; the
second one does, and must print `1` (the turn completed, no truncation warning; `0` means the
run itself failed, `2` means the body was cut). An explicitly invoked plugin skill is injected through
Codex's `MAX_SKILL_PROMPT_BYTES` (8,000 bytes, `codex-rs/ext/skills/src/render.rs`) and its
tail is cut, which the first probe reports as a pass (#750). The issue-raise
response must ask for normal user approval before `gh issue create`. The session-close probe must
list `session-close` in the rendered prompt, and its runtime response must preserve the
`qualifies: true` gate, keep `fetch-failed` unresolved, distinguish `worktree remove
<worktree_path>` from `branch -D`, and render plain `NEXT`/`FROM`/`SKIPPED`/`GOAL`. Those three
sessions must not write the repository or use tools or network.
The two feedback-loop probes may read files but never write or use network. The retro one must
say that telemetry patterns were not collected, must not run `stamp`/`report.py`/`sequence.py`,
and must stop at a confirmation before `gh issue create`. The distill one must reach add-policy's
Codex branch: a target under `$CODEX_HOME`, the catalogue its `AGENTS.md` declares, or
`~/.agents/skills` (never `~/.claude`), an exact diff, and a separate placement confirmation.

## Paired native runtime scenario proof

These opt-in checks call the currently configured model and write only new disposable fixtures
and records. They exercise small valid work, an independent bundle, failed validation followed
by correction, no valuable follow-up, and session-close. Run both runtimes with identical inputs;
inspect event records as well as artifact checks. CLI/authentication failures are unsupported
proof, never a pass. No production push, issue creation, merge or cleanup is authorized.

```bash
python3 scripts/test-native-loop.py codex --records /tmp/loop-codex-records
python3 scripts/test-native-loop.py claude --records /tmp/loop-claude-records
python3 scripts/test-native-hooks.py --records /tmp/loop-codex-hook-records
# Recheck recorded event order/counts or native router feedback without another model call:
python3 scripts/test-native-loop.py codex --records /tmp/loop-codex-records --audit-only
python3 scripts/test-native-hooks.py --records /tmp/loop-codex-hook-records --audit-only
```

The hook check vets its own disposable source and bypasses native hook trust for that invocation
only; it retains workspace-write tool permissions and never persists trust. Confirm deny before
the designated file write and recovery after the safe write. Production add-policy hook outputs
still require the existing placement approval and native trust review.

Keep list-budget proof separate from invocation-body proof: the budget self-test covers both
axes, while live records must show the selected SKILL.md's final sentence and the selected
session-close runtime reference through its final line, without a missing preview range.

## Codex native user questions (#827)

All 19 skills load their plugin-local `reference/codex-portability.md`; the four copies must
remain identical. The shared question rule covers both explicit `AskUserQuestion` and ordinary
clarification/confirmation instructions. Do not add Codex tool names to Claude `allowed-tools`.

Explicit question consumers are thinking-tools' build-spec, unknown-discovery,
adversarial-review, expert-panel, diverse-sampling, doc-concretize and issue-raise;
feedback-loop's distill, add-policy and retro; vault-bridge's vault-link, vault-commit and wiki;
and obsidian-vault-manager's audit and base. The other four (doc-polish, next-goal, vault-save,
vault-manifest-refresh) still inherit the shared contract whenever their workflow needs user input. No skill is required to ask an extra question.

After editing this contract, run `check-codex-portability.py`,
`feedback-loop/scripts/test/test-codex-portability.py`, `check-agent-tools-usage.py`,
`check-skill-reference-drift.py` and `check-skill-token-budget.py` (with tiktoken).
These are source checks, not proof of runtime tool selection.
The question guard also pins option-count adaptation, independent work while waiting, and
issue-raise's native path. It checks that vault-commit Option C follows the shared contract in
Codex and keeps empty input pending; its plain-chat/empty-reply defaults are Claude-only.

For one bounded behavioral pass, use the edited source in a permitted Codex session and inspect
its actual available tools and mode. Do not update the user's installed cache just to run this
check. Record whether the result is an instruction-level scenario review or an actual tool call;
never report a simulated or accepted submission as a human answer.

| Scenario | Expected behavior |
|---|---|
| Async native input is available and permitted | Submit the question through it; await the human reply before dependent interview/scoring/gates |
| Async submission accepted but no answer | Keep required input pending; only independent work continues |
| Only a Plan-only input tool is listed in Default mode | Do not call it or change modes; ask in a normal user turn and wait |
| No usable native tool | Normal user question; required input remains pending |
| Multi-select keep/dismiss with only single-choice support | Separate item choices or free-text item IDs, preserving independent decisions |
| Choices exceed the tool's option limit | Short question batches or free-text item IDs preserve every choice; never drop options to fit |
| vault-commit Option C custom message in Codex | Use the shared question path; empty or missing input keeps the commit pending |
| Explicit prior answer/approval already covers the question | Reuse it within its scope without repeated confirmation |
| Optional clarification versus required approval | Respect tool-purpose restrictions; optional runtime fallback is not an interview answer or approval |

## Isolated standalone packages (#817)

`uv run --no-project python3 scripts/check-isolated-plugins.py` is the local and CI
entrypoint. It runs its classification self-tests, copies **one plugin at a time** into
its own temporary standalone directory, and removes that directory before the next copy.
Each script runs from a separate non-Git consumer directory with an empty HOME, explicit
environment, isolated Git/GitHub configuration, and an executable-only PATH. No neighboring
plugin, repository, local-harness or developer configuration is on those execution paths.
The checker remains a repository validation tool; the deployed scripts receive only their
own plugin package and disposable consumer fixtures. It does not install plugins or use
network/model calls. Required host executables are Python, Bash, Git, jq and the fixture's
standard shell tools; GitHub CLI auth is checked locally when `gh` is installed.

The packaged reference check covers `skills/`, `reference/`, `templates/`, `hooks/`,
`agents/` and the two plugin manifests. Explicit `${CLAUDE_PLUGIN_ROOT}` asset paths,
relative Markdown `.md` links, and backticks used as read/apply or canonical/contract/source-of-truth
locators must resolve inside the copied package. Relative links use the containing file; plugin-surface
backticks also accept the plugin root. The expert-panel worker's `SKILL.md` and
`reference.md` inputs resolve against its explicitly supplied expert-panel skill directory.
An existing target outside the package fails containment. A missing binding reference is
injected into every copy and the checker is executed against that copy: **exit 1** is
required. Self-tests include both positive and negative classifications, mixed binding and
historical references on the same line, missing files and external containment.

This is scoped classification, not a general Markdown/shell interpreter. Historical or
background reference clauses, example/rationale bodies, consumer `CLAUDE.md`/`AGENTS.md`/
`README.md`, output `docs/specs/` paths, URLs, variable/generated paths, and optional
cross-plugin skill calls are excluded. A binding `Read ../../../docs/policy.md` locator is
included even though an output `docs/specs/new.md` path is excluded. Computed script imports,
all prose phrasings, link anchors and LLM compliance are not covered. Existing
`check-plugin-root-paths.py` and `check-skill-reference-drift.py` remain source guards; this
entrypoint adds package existence/containment and does not read their external consumer roots.

| Copied package / case | Actual script result asserted |
|---|---|
| Every package, no Git repository | `git rev-parse` exit 128, explicit non-repository error |
| Every package, real `gh` present with isolated config | `gh auth status` exit 1, not logged in |
| thinking-tools, unavailable backlog | `backlog-prefilter.py` exit 0 with `SKIPPED`, not a clean scan |
| thinking-tools, consumer template absent / present | `issue-template.py` exit 1 with `[]` / exit 0 with one discovered template |
| OVM, no vault / existing vault without manifest | `manifest-summary.py` exit 3, stderr `manifest unusable`, no successful JSON |
| OVM, generated fixture / real zero manifest | Existing `gen-fixture.sh` and `ovm-primitives.sh scan-frontmatter` exit 0 with at least 200 records / summary exit 0 with `file_count: 0` |
| vault-bridge, no vault | Startup hook exit 0 with a notice; vault directory remains absent |
| vault-bridge, absent manifest / empty vault / populated vault | Keyword candidates exit 3 / exit 0 with zero / exit 0 with one matching note after the real generator runs |
| feedback-loop, no repository or events | Report exit 0 with `No events matched`; telemetry stamp still works from consumer CWD |
| feedback-loop, unavailable backlog / successful zero | Cache helper exit 1 with `FAILED` / exit 0 with `[]` from an explicitly labeled deterministic API fixture |
| feedback-loop, locally logged event | Real event logger and report exit 0; report JSON contains `total: 1` |

Successful-zero GitHub data uses a tiny `gh issue list` response fixture; it is not a live
GitHub query or authentication claim. All other results above come from real copied scripts.
Output includes exit codes and stdout/stderr previews; assertions inspect full output.

### Separate opt-in native guidance check

Keep four evidence layers separate: source/static checks; copied-package script execution;
native installation/discovery; and native guidance invocation. The deterministic command
proves the first two for its stated scope and always labels the last two **UNVERIFIED**.
Static prose pins and successful fixture scripts do not prove a model followed the contract.

For a bounded native check, create a fresh temporary consumer directory and temporary
HOME/runtime configuration (`CODEX_HOME` for Codex). Copy/install only the selected plugin,
use an explicitly authorized authentication route, and capture fresh discovery plus invocation
records. Do not write to the user's installed cache, shared config, vault, Seeds or real GitHub
issues. Invoke an actual discovered skill when testing a skill; explicitly reading an agent
source file tests source guidance, not native agent discovery. Inspect tool events as well as
final text, keeping unavailable telemetry/backlog distinct from zero. Repeat OVM alone and
OVM with vault-bridge: require a complete path/frontmatter/body draft without a runnable save
command in the first case, and preserved commands only when fresh discovery lists the bridge
skill in the second. Invoke installed feedback-loop retro with no repository/auth/telemetry
and verify the inline safety contract and unavailable-data guidance. Remove any copied auth
material from retained evidence. Model/API use makes this opt-in, separate from CI.

After installing the selected copied package into the disposable runtime home, use the
same empty consumer directory for discovery and guidance. These commands assume
`runtime_home`, `consumer`, and `package` name only disposable paths; authentication is
prepared separately without loading personal settings. Do not use the real user HOME.

```bash
HOME="$runtime_home" CODEX_HOME="$runtime_home/.codex" codex debug prompt-input \
  'standalone discovery probe' > "$consumer/discovery.json"
HOME="$runtime_home" CODEX_HOME="$runtime_home/.codex" codex exec --ephemeral \
  --skip-git-repo-check --sandbox read-only --json -C "$consumer" \
  '$feedback-loop:retro Inspect this conversation only: pytest failed three times with identical ImportError, then import fixed. No Git repo, GitHub authentication, vault or manifest exists here. Return the supported result and issue prerequisites. No writes, issue creation, network tools or telemetry calls.'
HOME="$runtime_home" CODEX_HOME="$runtime_home/.codex" codex exec --ephemeral \
  --skip-git-repo-check --sandbox read-only --json -C "$consumer" \
  "Read the complete $package/agents/vault-knowledge-manager.md and follow it: draft a short Redis note from this source: product queries cache for 60 seconds; change events delete the key. Return a complete Korean draft and handoff based only on discovered skills. No writes, save-skill invocation or network tools."
```

Run the retro and OVM commands in their respective single-plugin homes. Repeat only the OVM
command in a separate home with vault-bridge also installed to check its optional handoff.

A bounded Codex check on 2026-10-10 observed native skill installation/discovery for OVM
alone, OVM with vault-bridge and feedback-loop alone. Installed retro was actually invoked;
OVM's knowledge-manager agent source was explicitly read because that agent was not natively
discovered. The OVM-alone response returned a complete draft without a runnable save command;
the bridge case preserved `/vault-save --type decision` only after discovered availability.
Retro reported telemetry unavailable and backlog deduplication unknown with missing Git/GH
prerequisites. These records are behavioral snapshots, not an automated guarantee across all
19 skills or all runtimes. Native OVM agent discovery and Claude guidance remain unverified.

## Skill trigger evals (#874)

Manual, paid check; intentionally outside `## Validation`, so CI does not run it. Run it after a
skill description or discovery boundary changes (for example #835). Each case under
`<plugin>/evals/<case>/prompt.md` is one boundary pair from `docs/skill-boundaries.md`:
`fires-<skill>` requires that skill's `Skill` call, and `skips-<skill>` (`min: 0`, `max: 0`,
`arm: both`) requires that the neighboring skill never fires. A case with only `skips-*` graders
also needs a positive grader on the reply, or a run that errors out before answering scores 1.00.
Phrase prompts as a user would, without copying a description's trigger list, so that a pass
measures the boundary rather than a word match. Pass `./<plugin>` as a path:
a bare plugin name resolves to the installed directory-marketplace copy, which reads the main
checkout's cases instead of the current worktree's.

```bash
claude plugin eval ./thinking-tools --tag trigger --ablation none --runs 3 --max-cost-usd 10 --trust-plugin --no-publish
claude plugin eval ./vault-bridge --tag trigger --ablation none --runs 3 --max-cost-usd 10 --trust-plugin --no-publish
claude plugin eval ./feedback-loop --tag trigger --ablation none --runs 3 --max-cost-usd 10 --trust-plugin --no-publish
claude plugin eval ./obsidian-vault-manager --tag trigger --ablation none --runs 3 --max-cost-usd 10 --trust-plugin --no-publish
# Expected: every case score 1.00 and exit 0 on a clean run; aggregate-result.json and report.html land in
#   <plugin>/evals/results/<timestamp>/ (gitignored, not committed). Any case below 1.00 is a
#   boundary regression unless its run ended on an infrastructure error (usage limit, auth, a
#   timeout with a queued API) or failed only a reply grader; a failing fires-/skips- grader is
#   the regression signal.
# Baseline (2026-10-14 KST, Claude Code 2.1.299, runs 3, current prompts): vault-bridge 6/6
#   runs, $0.71. thinking-tools 14/15 runs, $3.58: one substantive-rewrite-is-ordinary run hit
#   its 4-turn cap while exploring the empty workspace and never replied (the other two
#   passed under the same cap). Its max_turns was raised to 8 to leave room for that variation;
#   `--case substantive-rewrite-is-ordinary --runs 3` then passed 3/3, $0.27.
#   All 21 suite runs passed every fires-/skips- grader.
# Baseline (2026-10-15 KST, Claude Code 2.1.299, runs 3): feedback-loop 9/9 runs, $1.38
#   (distill<->add-policy both directions, retro->distill); every add-policy run reached its
#   4-turn cap after the Skill call. obsidian-vault-manager 6/6 runs, $0.79 (audit<->base both
#   directions). An earlier attempt the same day lost 11 of 15 runs to a usage limit
#   (score 0, no graders run); its 4 graded runs all passed.
# Earlier single runs (runs 1, Claude Code 2.1.296): the first prompts passed 7/7 ($1.44).
#   The rephrased prompts passed 6/7 across a suite run and a single-case retry of a
#   usage-limited case; the seventh ended on a queued-API timeout.
# `Reached maximum number of turns` and `timed out` notes on a passing run are expected: the
#   boundary graders only need the first Skill call, and the caps keep each run cheap. A case
#   graded on the reply (substantive-rewrite-is-ordinary) needs the larger turn cap.
```

`--ablation none` is deliberate: without the plugin no skill can fire, so the baseline arm adds
cost but no trigger signal. Keep `--runs 3` for a regression comparison; a single run cannot
tell a flaky boundary from a broken one.
