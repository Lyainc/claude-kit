#!/usr/bin/env python3
"""Report top events, outcome distribution, and weekly trend.

Phase 1 W2 deliverable. Skeleton here covers --top counts; the latency/trend
sections expand once we have a week of dogfooding data.

Usage:
    report.py [--since=Nd] [--plugin=NAME|all] [--event=NAME|all]
              [--top=N] [--format=table|json]
"""

from __future__ import annotations

import argparse
import json
import math
import os
import re
import subprocess
import sys
from collections import Counter
from datetime import datetime, timedelta, timezone
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
PLUGIN_DIR = SCRIPT_DIR.parent          # feedback-loop/
REPO_ROOT = PLUGIN_DIR.parent           # repo root (holds */skills/*/SKILL.md)
PLUGIN_MAP = SCRIPT_DIR / "plugin-map.json"  # same file event-logger.sh reads


def load_plugin_map() -> dict[str, str]:
    """bare name -> plugin, from the same hand-maintained table event-logger.sh's
    resolve_plugin() reads. `{}` on any read/parse error (report.py must never
    crash on a missing/corrupt map — just falls back to no third-party split)."""
    try:
        return json.loads(PLUGIN_MAP.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}


def resolve_events_dir() -> Path:
    """Events live in a user-writable dir, NOT the plugin install cache.

    Single shared rule (mirrors event-logger.sh + retro):
        ${CLAUDE_KIT_TELEMETRY_DIR:-${CLAUDE_PROJECT_DIR}/.claude-kit/telemetry/events}
    CLAUDE_PROJECT_DIR falls back to the git toplevel, then CWD (CLI / test
    invocation). Plain CWD alone reads the wrong dir when invoked from a
    subdirectory — the same slip that scattered write-side dirs across 5 subdirs.
    """
    env = os.environ.get("CLAUDE_KIT_TELEMETRY_DIR")
    if env:
        return Path(env)
    proj = os.environ.get("CLAUDE_PROJECT_DIR") or _git_toplevel() or os.getcwd()
    return Path(proj) / ".claude-kit" / "telemetry" / "events"


def _git_toplevel() -> str | None:
    # Deliberately duplicated in validate-schema.py. feedback-loop scripts are
    # standalone entrypoints (CON-5 leaf-standalone) — no shared module exists to
    # import, and adding one for 10 lines would break that convention.
    try:
        out = subprocess.run(
            ["git", "rev-parse", "--show-toplevel"],
            capture_output=True, text=True, timeout=5,
        )
        return out.stdout.strip() or None
    except Exception:
        return None


EVENTS_DIR = resolve_events_dir()

# Cost-per-MTok ($), standard API sticker prices with 5m cache writes.
# Verified 2026-10-08 against Anthropic's official documentation:
# https://platform.claude.com/docs/en/models/overview (5.5 API IDs)
# https://platform.claude.com/docs/en/about-claude/pricing (all four rates)
# https://platform.claude.com/docs/en/models/sonnet-5/overview (Sonnet 5 correction)
# https://platform.claude.com/docs/en/about-claude/models/model-ids-and-versions
# Fable 5.2 and Opus/Sonnet 5.6 rates verified 2026-12-22 (about-claude/pricing).
# IDs from 4.6 onward are dateless pinned snapshots; do not invent date aliases.
# Haiku 4.5's exact dated ID is confirmed by the model-ID documentation above.
# Cache reads are 0.025x input on Fable 5.1/5.2, 0.05x on Opus/Sonnet 5.5/5.6,
# and 0.1x on the older models.
# Rates are current sticker prices, not historical invoices; discounts, fast
# mode, residency, and 1h TTL are outside this view's standard-rate convention.
MODEL_PRICING = {
    "claude-fable-5":            {"input": 10.00, "output": 50.00, "cache_write": 12.50, "cache_read": 1.00},
    "claude-fable-5-1":          {"input": 10.00, "output": 50.00, "cache_write": 12.50, "cache_read": 0.25},
    "claude-opus-5":             {"input": 5.00,  "output": 25.00, "cache_write": 6.25,  "cache_read": 0.50},
    "claude-sonnet-5":           {"input": 2.00,  "output": 10.00, "cache_write": 2.50,  "cache_read": 0.20},
    "claude-opus-5-5":           {"input": 4.00,  "output": 20.00, "cache_write": 5.00,  "cache_read": 0.20},
    "claude-sonnet-5-5":         {"input": 2.00,  "output": 10.00, "cache_write": 2.50,  "cache_read": 0.10},
    "claude-opus-5-6":           {"input": 4.00,  "output": 20.00, "cache_write": 5.00,  "cache_read": 0.20},
    "claude-sonnet-5-6":         {"input": 2.00,  "output": 10.00, "cache_write": 2.50,  "cache_read": 0.10},
    "claude-fable-5-2":          {"input": 8.00,  "output": 40.00, "cache_write": 10.00, "cache_read": 0.20},
    # Haiku 4.5's real runtime model ID carries a date suffix, unlike the other
    # three (#510 item 1 / #511) — keyed on the exact string the SessionStart
    # hook payload emits.
    "claude-haiku-4-5-20251001": {"input": 1.00,  "output": 5.00,  "cache_write": 1.25,  "cache_read": 0.10},
}


# Verified 2026-10-08:
# https://platform.claude.com/docs/en/models/haiku-5-5/overview
# Prompt <=100,000 tokens: input/output/5m-write/read = $0.10/$0.50/$0.125/$0.01.
# Prompt >100,000 tokens: input/output/5m-write/read = $0.50/$2.50/$0.625/$0.05.
# event-logger.sh extracts tool_response.usage counters but records neither
# single-request provenance nor a complete request prompt length. The free-form
# event schema does not guarantee either. Even a sum of all three input counters
# cannot certify the tier: aggregated short requests can exceed 100K. Do not
# infer a tier from counters, output length, or the [1m] capacity marker.
_UNRESOLVED_MODEL_PRICING = {
    "claude-haiku-5-5": "요청별 전체 프롬프트 길이·단일 요청 여부 미확인: "
                        "100K 이하/초과 차등 단가로 비용 미확정",
}


def _model_id(model: str | None) -> str | None:
    """Accept exact IDs and the existing Claude Code [1m] capacity marker only."""
    if not isinstance(model, str) or not model:
        return None
    return model.removesuffix("[1m]")


def _pricing_for(model: str | None) -> dict | None:
    """Exact lookup: registered dated IDs work, arbitrary extensions never do.

    A recognized tiered model returns None until the event contract can establish
    its request-level tier; token_cost_view reports that reason separately.
    """
    return MODEL_PRICING.get(_model_id(model))

# meta key -> token-kind label used throughout the cost view.
_TOKEN_META_KEYS = {
    "input_tokens": "input",
    "output_tokens": "output",
    "cache_creation_tokens": "cache_write",
    "cache_read_tokens": "cache_read",
}

# HONESTY BOUNDS — read before interpreting (mirrors rule-fire liveness above):
#  - token-count share and cost share are DIFFERENT rankings on the same data — cache
#    reads are ~94% of tokens but ~49% of cost, cache writes are ~5% of tokens but
#    ~32% of cost (measured, Sonnet 5, #499/#500). Never read one ranking as a stand-in
#    for the other.
#  - cost is priced per-event from that event's meta.model; an event with no model or
#    an unregistered model contributes to the token totals but NEVER to cost — there is
#    no estimated/blended rate. Known tiered models without request-level evidence
#    are excluded too, with a reason. If zero events carry a priced model, the cost column is
#    omitted entirely rather than guessed.
#  - rates are official sticker price (see MODEL_PRICING comment) — not the actual bill.
_COST_CAVEAT = (
    "토큰 수 순위 ≠ 비용 순위(캐시읽기: 토큰 최대·비용 중간, 캐시쓰기: 토큰 최소·비용 상위권). "
    "비용은 event.meta.model이 있고 단가표에 등록된 이벤트에서만 계산 — 없으면 그 이벤트는 "
    "비용 열에서 제외(추정치로 채우지 않음). 요청별 가격 구간을 확인할 수 없는 모델도 "
    "비용 미확정으로 제외하며 사유를 표시. 비용은 계산 가능한 이벤트의 부분합. "
    "단가는 현재 공식 sticker price(5분 캐시쓰기)로 과거·실제 청구액과 다를 수 있음."
)


def token_cost_view(events: list[dict]) -> dict:
    """Aggregate token counts and priced cost per kind (input/output/cache_write/cache_read).

    Token totals sum every event carrying a numeric token field, regardless of model.
    Cost is priced per-event against MODEL_PRICING using that event's meta.model; an
    event with no model or an unregistered model contributes to tokens but is excluded
    from cost — see _COST_CAVEAT. Known models lacking request-level tier evidence
    are also excluded, with reasons. `cost` is None when no event could be priced.
    """
    tokens = {"input": 0, "output": 0, "cache_write": 0, "cache_read": 0}
    cost = {"input": 0.0, "output": 0.0, "cache_write": 0.0, "cache_read": 0.0}
    priced_events = 0
    excluded_events = 0
    unpriced_models: set[str] = set()
    exclusion_reasons: dict[str, str] = {}

    for e in events:
        meta = e.get("meta")
        if not isinstance(meta, dict):
            continue
        present = {
            kind: meta[key]
            for key, kind in _TOKEN_META_KEYS.items()
            if isinstance(meta.get(key), (int, float)) and not isinstance(meta.get(key), bool)
        }
        if not present:
            continue
        for kind, v in present.items():
            tokens[kind] += v

        model = meta.get("model")
        rates = _pricing_for(model)
        if rates is None:
            excluded_events += 1
            label = model if isinstance(model, str) and model else "(model 없음)"
            unpriced_models.add(label)
            exclusion_reasons[label] = _UNRESOLVED_MODEL_PRICING.get(
                _model_id(model), "model 없음 또는 미등록",
            )
            continue
        priced_events += 1
        for kind, v in present.items():
            cost[kind] += v / 1_000_000 * rates[kind]

    return {
        "tokens": tokens,
        "cost": cost if priced_events > 0 else None,
        "priced_events": priced_events,
        "excluded_events": excluded_events,
        "unpriced_models": sorted(unpriced_models),
        "exclusion_reasons": dict(sorted(exclusion_reasons.items())),
    }


# Stale threshold for lifecycle view (days since last use).
_STALE_DAYS = 14
# Bottom-N threshold for lifecycle view.
_BOTTOM_N = 5

# Interpretation guide — hardcoded per DoD.
_LIFECYCLE_CAVEAT = (
    "측정범위: claude-kit 레포 내 세션 기준 (telemetry Option A). "
    "집계 단위: 호출 1회(skill_invoke outcome=started) — 이벤트 수가 아님(#696)"
)
# NOTE: vault-bridge is deliberately NOT named here — it ships agents/commands/
# hooks but no skills/, so it can never appear in this skills-catalog view
# (isolated-critique LOW finding, 2026-06-10).
#
# #707: a prior version of this guide carved out thinking-tools as an
# "in-repo 사용 본질" exception to _LIFECYCLE_CAVEAT's own scope limit, on the
# strength of OVM being "the representative class" — but thinking-tools is
# designed to be repo-independent (root README: usable for planning/writing/
# research regardless of the codebase), so its never-fired is exactly the case
# the caveat already covers, not an exception to it. No skill in this catalog
# is currently confirmed to be claude-kit-repo-bound, so the guide applies the
# caveat uniformly instead of guessing a class.
_LIFECYCLE_GUIDE = (
    "해석 가이드: 이 표는 claude-kit 레포 내 세션만 본다(위 캐비어트와 같은 범위). "
    "그 한계는 어떤 스킬에도 예외 없이 적용되므로, never-fired는 먼저 측정범위 밖 "
    "사용 가능성을 의심하고, 그걸로 설명이 안 될 때만 죽은 표면으로 판단하세요."
)


def load_events(since_days: int | None = None):
    if not EVENTS_DIR.is_dir():
        return []
    cutoff = None
    if since_days is not None:
        cutoff = (datetime.now(timezone.utc) - timedelta(days=since_days)).date()
    events = []
    for path in sorted(EVENTS_DIR.glob("events-*.jsonl")):
        try:
            d = datetime.strptime(path.stem[len("events-"):], "%Y-%m-%d").date()
        except ValueError:
            continue
        if cutoff and d < cutoff:
            continue
        with path.open(encoding="utf-8") as f:
            for raw in f:
                raw = raw.strip()
                if not raw:
                    continue
                try:
                    events.append(json.loads(raw))
                except json.JSONDecodeError:
                    continue
    return events


def parse_since(s: str | None) -> int | None:
    if not s or s == "all":
        return None
    if not s.endswith("d"):
        raise SystemExit("--since must be 'Nd' or 'all'")
    return int(s[:-1])


def collect_durations(events: list[dict]) -> list[float]:
    """Pull numeric meta.duration_ms values across events.

    Only events whose meta carries a non-null numeric duration_ms count. Events
    with empty meta, a null duration_ms (no timing datum), or a non-numeric value
    are skipped — so the latency stats reflect real timing samples only. bool is
    explicitly rejected (it is an int subclass in Python).
    """
    durations: list[float] = []
    for e in events:
        meta = e.get("meta")
        if not isinstance(meta, dict):
            continue
        d = meta.get("duration_ms")
        if isinstance(d, bool) or not isinstance(d, (int, float)):
            continue
        durations.append(float(d))
    return durations


def percentile(sorted_vals: list[float], q: float) -> float:
    """Nearest-rank percentile (q in [0,1]) over a pre-sorted list.

    Nearest-rank avoids interpolation ambiguity and matches the "pick the
    sample at rank ceil(q*N)" definition used for small-N dogfooding data.
    """
    if not sorted_vals:
        raise ValueError("percentile of empty list")
    n = len(sorted_vals)
    rank = max(1, math.ceil(q * n))
    return sorted_vals[rank - 1]


def latency_stats(events: list[dict]) -> dict | None:
    """Return {count, p50, p95} over events carrying meta.duration_ms, or None.

    None signals "no timing samples" so callers can render a skip line rather
    than fabricating zeros.
    """
    durations = collect_durations(events)
    if not durations:
        return None
    durations.sort()
    return {
        "count": len(durations),
        "p50": percentile(durations, 0.50),
        "p95": percentile(durations, 0.95),
    }


def latency_by_event(events: list[dict]) -> dict[str, dict[str, float | int]]:
    """Per-event-type latency p50/p95, keyed by the logical `event` field.

    Buckets events by their `event` value (skill_invoke / agent_spawn / stop /
    ...) and runs latency_stats on each bucket. Only event types that carry at
    least one numeric meta.duration_ms sample appear in the result — a type with
    no timing samples is omitted entirely (latency_stats returns None), mirroring
    the overall-latency "no datum → skip" contract rather than fabricating zeros.

    This composes with the caller's --event filter for free: callers filter the
    events list before passing it in, so a one-type filter yields a single-bucket
    breakdown and the unfiltered list yields the full per-type split.
    """
    buckets: dict[str, list[dict]] = {}
    for e in events:
        buckets.setdefault(e.get("event", "?"), []).append(e)
    out: dict[str, dict] = {}
    for ev_type, bucket in buckets.items():
        stats = latency_stats(bucket)
        if stats is not None:
            out[ev_type] = stats
    return out


_VERSION_DIR_RE = re.compile(r"^\d+\.\d+\.\d+$")


def scan_skill_catalog(repo_root: Path | None = None) -> list[str]:
    """Return sorted list of '{plugin}:{skill}' identifiers from SKILL.md files.

    Glob pattern: <repo_root>/*/skills/*/SKILL.md (depth-2 only, no hidden dirs).
    plugin = first path component (e.g. 'thinking-tools').
    skill  = third path component (e.g. 'expert-panel').

    Plugin-cache installs (`cache/{marketplace}/{plugin}/{version}/scripts/...`)
    insert a semver version directory between the plugin name and its content,
    so <repo_root> (PLUGIN_DIR.parent) lands one level too deep for the pattern
    above — it matches `{version}/skills/*/SKILL.md` and the version string gets
    read as the plugin name (#522, e.g. `4.0.1:retro`), which then never matches
    a real `qualified_name` and the lifecycle view reports every skill
    never-fired. Detected by the first path component looking like a version;
    when it does, the scan retries one level up with an extra path segment for
    the version layer, skipping any version dir carrying a `.orphaned_at`
    marker (the cache keeps every version it ever installed, each still
    holding its own SKILL.md files — without this filter a skill retired in
    a later version keeps reappearing as permanently never-fired via its
    stale old-version copy, the same false signal #522 was written to kill,
    just relocated. Verified live: every plugin here has exactly one
    non-orphaned version).
    """
    root = repo_root if repo_root is not None else REPO_ROOT
    catalog: set[str] = set()
    for skill_md in root.glob("*/skills/*/SKILL.md"):
        parts = skill_md.relative_to(root).parts
        # Expected: (plugin, 'skills', skill_name, 'SKILL.md') → 4 parts
        if len(parts) != 4:
            continue
        plugin, _, skill_name, _ = parts
        if _VERSION_DIR_RE.match(plugin):
            return _scan_cache_layout(root.parent)
        # Skip hidden directories
        if plugin.startswith("."):
            continue
        catalog.add(f"{plugin}:{skill_name}")
    return sorted(catalog)


def _scan_cache_layout(cache_root: Path) -> list[str]:
    """plugin/version/skills/skill_name/SKILL.md, one level above the repo-shape root.

    Skips any {plugin}/{version} dir marked `.orphaned_at` — the plugin manager
    keeps every version it ever installed, so an unfiltered scan would keep
    resurrecting skills retired in a newer version via their stale old-version
    SKILL.md.
    """
    catalog: set[str] = set()
    for skill_md in cache_root.glob("*/*/skills/*/SKILL.md"):
        parts = skill_md.relative_to(cache_root).parts
        # Expected: (plugin, version, 'skills', skill_name, 'SKILL.md') → 5 parts
        if len(parts) != 5:
            continue
        plugin, version, _, skill_name, _ = parts
        if plugin.startswith("."):
            continue
        if (cache_root / plugin / version / ".orphaned_at").exists():
            continue
        catalog.add(f"{plugin}:{skill_name}")
    return sorted(catalog)


def claude_kit_owned_names(repo_root: Path | None = None) -> set[str]:
    """Bare skill+agent names owned by a claude-kit plugin in this repo.

    Union of scan_skill_catalog()'s skill names (stripped of the 'plugin:'
    prefix) and every */agents/*.md stem. Used to classify a plugin=unknown
    event as a real attribution failure (name IS ours, map missed it) vs no
    attribution target existing at all (name isn't ours — native command,
    machine-level skill, built-in agent, or a plugin outside claude-kit; #664).
    """
    root = repo_root if repo_root is not None else REPO_ROOT
    names = {qn.split(":", 1)[1] for qn in scan_skill_catalog(root)}
    # Detect the same plugin-cache layout scan_skill_catalog falls back to
    # (#522), so agents get globbed from the matching root.
    agents_root = root
    for skill_md in root.glob("*/skills/*/SKILL.md"):
        plugin = skill_md.relative_to(root).parts[0]
        if _VERSION_DIR_RE.match(plugin):
            agents_root = root.parent
        break
    if agents_root is root:
        for agent_md in root.glob("*/agents/*.md"):
            parts = agent_md.relative_to(root).parts
            if len(parts) == 3 and not parts[0].startswith("."):
                names.add(agent_md.stem)
    else:
        for agent_md in agents_root.glob("*/*/agents/*.md"):
            parts = agent_md.relative_to(agents_root).parts
            if len(parts) != 4 or parts[0].startswith("."):
                continue
            plugin, version, _, _ = parts
            if (agents_root / plugin / version / ".orphaned_at").exists():
                continue
            names.add(agent_md.stem)
    return names


def classify_unknown(events: list[dict], repo_root: Path | None = None) -> dict:
    """Split plugin=unknown events into attribution_failure / third_party / no_target
    (#664, #701).

    attribution_failure: bare name IS a claude-kit-owned skill/agent (plugin-map.json
    missed it — a real drift bug, auto-verified against this repo's skills/agents
    dirs by test-plugin-map-drift.py).

    third_party: bare name resolves via plugin-map.json to a plugin OUTSIDE
    claude-kit (a hand-curated addition, e.g. "ponytail" -> "ponytail" — same file,
    same lookup event-logger.sh's resolve_plugin() already does; report.py just
    also applies it retroactively to events logged before the map entry existed,
    since the map is read at analysis time here, not baked into the log line).
    Unlike attribution_failure, nothing scans an external catalog to keep this
    set in sync — it is added by hand, one collision-free name at a time.

    Caveat: once a name is in plugin-map.json, event-logger.sh resolves it to
    its real plugin at LOG time too, so it never becomes plugin=unknown again —
    third_party only ever counts pre-existing events logged before the map
    entry existed. Its count/ratio naturally decays toward 0 as those events
    age out of a --since window; a falling third_party_ratio means the backfill
    is aging out, not that third-party attribution regressed.

    no_target (#701 design decision, not a backfill gap): everything else —
    native commands, machine-level skills (~/.claude/skills/*, e.g. "wrap"),
    built-in agents ("general-purpose", "Explore"), AND any third-party plugin
    name that collides with a native/built-in skill of the same bare name (e.g.
    "code-review" is both a claude-plugins-official skill AND this harness's
    native code-review command — mapping the bare name would silently
    misattribute every native-command invocation whenever the plugin one wasn't
    actually meant, which is worse than staying "unknown"). Resolving those
    collisions, or the general case, would require reading machine state
    (~/.claude/plugins/cache/*/*/skills/*, or the global, cross-project
    ~/.claude/plugins/installed_plugins.json) at report time. Rejected: that
    directory is genuinely machine state, not repo state — it spans every
    project on the machine (verified: installed_plugins.json's ponytail entries
    carry projectPath rows for four unrelated repos), churns independently of
    claude-kit's git history (installs/uninstalls happen outside any commit),
    and would make `--since=all` retroactively misattribute historical events
    to whatever happens to be installed *now*, not what was installed when the
    event was logged. It would also have to run in event-logger.sh's hot path
    to attribute at log time (every skill_invoke/agent_spawn/command_run hook),
    which the header's Invariants section requires to stay lockless/cheap — a
    filesystem walk over every installed marketplace on every event breaks
    that. So: no machine-state read, anywhere. Third-party attribution stays
    opt-in and hand-curated in plugin-map.json, scoped to names with no
    collision risk.
    """
    owned = claude_kit_owned_names(repo_root)
    plugin_map = load_plugin_map()
    third_party_names = set(plugin_map) - owned
    unknown_events = [e for e in events if e.get("plugin") == "unknown"]
    attribution_failure = sum(1 for e in unknown_events if e.get("name") in owned)
    third_party = sum(1 for e in unknown_events if e.get("name") in third_party_names)
    no_target = len(unknown_events) - attribution_failure - third_party
    return {
        "total_unknown": len(unknown_events),
        "attribution_failure": attribution_failure,
        "third_party": third_party,
        "no_target": no_target,
    }


# Skills whose `{plugin}:{skill}` identity changed because their DEPLOYMENT UNIT moved between
# plugins. The catalog is scanned from the current tree, so it only ever holds the new name; every
# event logged before the move still carries the old one and would silently fail the catalog
# match — dropping the skill's entire history and reporting it as never-fired. That is the exact
# signal a migration most needs to keep: it is how you tell afterwards whether the move helped.
#
# Keyed old -> current, append-only. An entry is only ever added, never edited: the old name is a
# fact about events already on disk, so rewriting one silently re-orphans that history.
#
# SCOPE — deliberately the lifecycle view only. The `top` view keys on (plugin, event, name) and
# is left alone: it answers "where did events come from", so a move genuinely does produce two
# rows, and collapsing them would erase the record of when the skill lived where. The lifecycle
# view answers "is this skill alive", which is the question a split identity gets wrong. Reading
# both, one skill's counts can appear once here and split across two plugin rows there — that is
# the two views measuring different things, not a disagreement.
#
# WHY NOT key the whole view on the bare `name` instead (the one-line alternative weighed in
# #645): nothing today collides — all 19 skills across the four plugins have distinct names — but
# bare-name keying merges any FUTURE collision into one bucket with no error, and this view's only
# job is to be trustworthy about counts. A silent merge in a measurement instrument is worse than
# a table that grows by one line per migration (migrations are rare; this is the first).
_SKILL_RENAMES = {
    # #645, 2026-08-20: /wiki's deployment unit moved OVM -> vault-bridge. Layer verdict
    # unchanged (#304 straddler stands) — only which plugin ships it.
    "obsidian-vault-manager:wiki": "vault-bridge:wiki",
}


def canonical_skill_id(qualified_name: str) -> str:
    """Map a historical `{plugin}:{skill}` identity onto its current one (identity if unmoved)."""
    return _SKILL_RENAMES.get(qualified_name, qualified_name)


def skill_lifecycle_view(
    events: list[dict],
    catalog: list[str] | None = None,
    stale_days: int = _STALE_DAYS,
    bottom_n: int = _BOTTOM_N,
    since_days: int | None = None,
) -> dict:
    """Derive per-skill lifecycle signals from events vs. catalog.

    Returns a dict with keys:
      catalog        - full catalog list
      never_fired    - skills with 0 events in the window
      stale          - skills whose last event is > stale_days ago (excluding never-fired)
      stale_note     - non-None when the --since window is too short to ever
                       contain a stale event (the section would be inert)
      bottom         - bottom_n skills by count (excluding never-fired), sorted ascending
      caveat         - measurement-scope caveat string
      guide          - interpretation guide string

    Matching: event['qualified_name'] == '{plugin}:{skill}' (catalog format),
    after `canonical_skill_id()` maps any pre-migration identity onto the current
    one (`_SKILL_RENAMES`) so a skill that changed plugins keeps its history
    instead of reading as never-fired.

    Counts CALLS, not events: only skill_invoke events with outcome == 'started'
    count (#696). The harness emits exactly one started per invocation regardless
    of the skill; counting every skill_invoke event instead conflated call count
    with event count, since some skills (retro) log an extra non-started
    skill_invoke line (Phase-3 emit, retro-telemetry.sh) that inflated their
    count relative to skills without one. A non-empty qualified_name is required.
    Staleness (last_seen) still tracks any skill_invoke event regardless of
    outcome, so a call whose started/completion lines land in different
    --since day-file windows stays visible as recently-used even on a window
    where it can't register a full count.
    """
    if catalog is None:
        catalog = scan_skill_catalog()

    catalog_set = set(catalog)
    now = datetime.now(timezone.utc)
    stale_cutoff = now - timedelta(days=stale_days)

    # Collect last-seen timestamp and counts per qualified_name from skill_invoke events.
    # last_seen tracks ANY skill_invoke event (not just started): a call whose
    # 'started' line falls outside this --since window's day-file cutoff while
    # its 'success'/'error' line doesn't (a call straddling the UTC day
    # boundary — real for a long-running skill like retro) must still register
    # as recently used for staleness purposes, even though it can't count as a
    # complete call without its started line (#696 fresh-review finding).
    last_seen: dict[str, datetime] = {}
    counts: Counter[str] = Counter()
    for e in events:
        if e.get("event") != "skill_invoke":
            continue
        qn = canonical_skill_id(e.get("qualified_name", ""))
        if not qn or qn not in catalog_set:
            continue
        if e.get("outcome") == "started":
            counts[qn] += 1
        ts_raw = e.get("ts", "")
        try:
            ts = datetime.fromisoformat(ts_raw.replace("Z", "+00:00"))
        except (ValueError, AttributeError):
            continue
        if qn not in last_seen or ts > last_seen[qn]:
            last_seen[qn] = ts

    # 1. never-fired: in catalog and NO skill_invoke event at all in the window.
    # Keyed on last_seen, not counts: counts only rises on outcome=='started'
    # (#696), so a call whose started line fell outside this window while its
    # success line didn't has counts==0 despite plainly having fired. Reporting
    # that as never-fired would newly mislabel a live skill as dead — the exact
    # class of untrustworthy count #696 exists to remove. Such a skill lands in
    # no section: it did fire (not never-fired) and recently (not stale), but
    # carries no complete call to rank in bottom-N. That silence is the honest
    # answer; a fabricated count would not be.
    never_fired = sorted(s for s in catalog if counts[s] == 0 and s not in last_seen)

    # 2. stale: has events but last seen > stale_days ago. Also keyed on
    # last_seen rather than counts, for the same reason — staleness asks "when
    # did this last fire", which every skill_invoke event answers regardless of
    # whether its outcome made it countable as a call.
    stale = sorted(
        s for s in catalog
        if s in last_seen and last_seen[s] < stale_cutoff
    )

    # A bounded --since window <= the stale threshold filters out every event old
    # enough to be stale BEFORE this view runs, so the section would render "(none)"
    # unconditionally. Surface that instead of silently hiding the one signal the
    # stale view exists for (isolated-critique MEDIUM finding, 2026-06-10).
    stale_note = None
    if since_days is not None and since_days <= stale_days:
        stale_note = (
            f"--since={since_days}d window cannot contain >{stale_days}d-old events; "
            "use --since=all or a window above the stale threshold"
        )

    # 3. bottom-N: skills with events, sorted by count ascending, top bottom_n
    fired = [(s, counts[s]) for s in catalog if counts[s] > 0]
    fired.sort(key=lambda x: (x[1], x[0]))
    bottom = fired[:bottom_n]

    return {
        "catalog": catalog,
        "never_fired": never_fired,
        "stale": stale,
        "stale_note": stale_note,
        "bottom": bottom,
        "caveat": _LIFECYCLE_CAVEAT,
        "guide": _LIFECYCLE_GUIDE,
    }


# Rule-fire liveness (G20 #258). HONESTY BOUNDS — read before interpreting:
#  - a fire = a guard CAUGHT a violation; it is NOT a compliance/adherence count.
#  - a perfectly-obeyed rule fires ZERO times, indistinguishable from a dead rule, so
#    0-fire is AMBIGUOUS (dead vs perfectly-internalized) — never read as "unfollowed".
#  - 0-fire rules are INVISIBLE here: telemetry only sees rules that fired >= 1 (there is
#    no landed-rule registry to diff against, unlike skills which have a SKILL.md catalog).
#    This view therefore never surfaces "inert" rules; it is an enforcement-LIVENESS tally
#    for rules that fired, nothing more. (consensus gate G1/G2, 2026-06-23.)
_RULE_FIRE_CAVEAT = (
    "rule_fire = enforcement liveness(위반이 잡힌 횟수)지 준수도 아님. "
    "0-fire는 telemetry에 안 보이고(레지스트리 미구현) 해석 불가(죽음/완벽내재화) — "
    "제거·재고려 신호로 쓰지 마세요. 측정범위: claude-kit 레포 내 세션 (Option A)."
)


# Liveness-type events (#491, extends G20 #258): these emit an enforcement/
# instrumentation heartbeat, not a real skill/agent/command invocation. Mixed into
# the general outcome distribution or Top N, a single noisy rule swamps real usage
# signal — rule_fire measured 52% of all events over a real 7d window (#491). Only
# rule_fire qualifies as of this writing: it is the sole VALID_EVENTS member whose
# outcome is a fire/catch signal rather than a start/success/error/blocked lifecycle
# state. Re-check VALID_EVENTS (validate-schema.py) before assuming this stays a
# one-element set.
LIVENESS_EVENTS = {"rule_fire"}


def rule_fire_view(events: list[dict]) -> dict[str, int]:
    """Per-rule_id fire counts from rule_fire events (enforcement liveness).

    Keyed by the rule identity the logger lifts into name/qualified_name
    (event-logger.sh rule_fire case: meta.rule_id -> name, so report's
    (plugin,event,name) `top` and this view both differentiate per rule rather
    than collapsing into one undifferentiated rule_fire bucket). Only rule_fire
    events count. See _RULE_FIRE_CAVEAT for the honesty bounds: this is a liveness
    tally, NOT a compliance measure, and 0-fire rules are structurally unobservable.
    """
    # One occurrence == one fire: this tally counts EVENTS, not meta.count (a
    # reserved/forward-provisioned key the liveness view does not consume). A fire
    # with no rule_id lands in "(unnamed rule)" — an honest catch-all (the reference
    # emitter always sets rule_id; anonymous fires under-specify, never over-claim).
    counts: Counter[str] = Counter()
    for e in events:
        if e.get("event") != "rule_fire":
            continue
        rid = e.get("name") or e.get("qualified_name") or "(unnamed rule)"
        counts[rid] += 1
    return dict(counts)


# Agent delegation distribution (#706 후속 — 위임 분포 계측, 그 이슈가 명시적으로 남겨둔 scope 항목).
# HONESTY BOUNDS:
#  - counts CALLS via outcome=='started' only (mirrors skill_lifecycle_view's #696 convention) —
#    an agent_spawn_end row must never double-count a spawn.
#  - this view cannot tell WHICH spawns were judgment/review delegations vs mechanical
#    collection/search (#706 실증 (e): the spawn record carries no task-content field) — it is a
#    raw distribution over ALL agent_spawn calls, not a "how many delegations lacked methodology"
#    count. general-purpose is fine for mechanical work; it is only suspicious when used FOR a
#    judgment/review task, which this view cannot itself distinguish.
_DELEGATION_CAVEAT = (
    "agent_spawn(outcome=started) 전량 기준 — 이 중 몇 건이 판정/리뷰 위임이었는지는 로그에 없다"
    "(#706 실증 (e), meta에 작업 내용 없음). general-purpose는 기계적 수집·탐색이면 정상이다. "
    "subagent_type을 안 준 호출(name 빈 문자열)도 하네스가 general-purpose로 돌리므로 "
    "general-purpose 비율에 포함돼 있고, unspecified는 그 안에서 타입을 아예 안 준 건수를 "
    "따로 보여주는 부분집합이다(둘을 더하면 이중계산). 두 ratio 모두 분모는 total이다. "
    "측정범위: claude-kit 레포 내 세션 "
    "(telemetry Option A)."
)


def agent_spawn_distribution_view(events: list[dict]) -> dict | None:
    """Per-agent-type agent_spawn call distribution.

    Buckets by `name` (event-logger.sh lifts .tool_input.subagent_type into name):
      - "general-purpose", and "" -> general_purpose bucket. An OMITTED subagent_type runs
        as general-purpose at the harness ("or omitting it — starts a fresh agent
        (general-purpose by default)"), so counting "" as a sibling bucket made this view's
        headline ratio a systematic undercount of the very thing it exists to report.
      - ""                 -> ALSO counted in `unspecified`, a SUBSET of general_purpose
        recording how many of those runs never named a type at all. Never add the two.
      - anything else      -> a named specialized-agent bucket

    Returns None when there are zero agent_spawn(started) calls in the window (mirrors
    token_cost_view's None-on-empty contract) rather than a zeroed/fabricated dict.
    """
    started = [e for e in events if e.get("event") == "agent_spawn" and e.get("outcome") == "started"]
    total = len(started)
    if total == 0:
        return None
    specialized: Counter[str] = Counter()
    explicit_general_purpose = 0
    unspecified = 0
    for e in started:
        name = e.get("name", "")
        if name == "general-purpose":
            explicit_general_purpose += 1
        elif name == "":
            unspecified += 1
        else:
            specialized[name] += 1
    general_purpose = explicit_general_purpose + unspecified
    return {
        "total": total,
        "specialized": dict(specialized),
        "general_purpose": {"count": general_purpose, "ratio": general_purpose / total},
        "unspecified": {"count": unspecified, "ratio": unspecified / total},
    }


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--since", default="7d", help="time window (e.g. '7d', 'all')")
    p.add_argument("--plugin", default="all")
    p.add_argument("--event", default="all")
    p.add_argument("--top", type=int, default=10)
    p.add_argument("--format", choices=("table", "json"), default="table")
    p.add_argument(
        "--top-include-liveness", action="store_true",
        help="include liveness events (rule_fire) in the Top N ranking "
             "(excluded by default, #491 — they drown out real usage signal)",
    )
    args = p.parse_args()

    since_days = parse_since(args.since)
    events = load_events(since_days)

    if args.plugin != "all":
        events = [e for e in events if e.get("plugin") == args.plugin]
    if args.event != "all":
        events = [e for e in events if e.get("event") == args.event]

    if not events:
        print(f"No events matched (since={args.since}, plugin={args.plugin}, event={args.event})")
        return 0

    # #491: liveness events (rule_fire) are enforcement heartbeats, not usage —
    # split them out before computing the outcome mix and Top N so a noisy rule
    # can't drown out real skill/agent/command signal. --top-include-liveness
    # restores the old undifferentiated behavior for Top N only; the outcome mix
    # always excludes them (they get their own liveness line below/in JSON).
    non_liveness = [e for e in events if e.get("event") not in LIVENESS_EVENTS]
    liveness_events = [e for e in events if e.get("event") in LIVENESS_EVENTS]
    top_source = events if args.top_include_liveness else non_liveness

    counts = Counter(
        (e.get("plugin", "?"), e.get("event", "?"), e.get("name", ""))
        for e in top_source
    )
    outcomes = Counter(e.get("outcome", "?") for e in non_liveness)
    liveness_by_event = Counter(e.get("event", "?") for e in liveness_events)
    plugin_unknown = sum(1 for e in events if e.get("plugin") == "unknown")
    unknown_ratio = plugin_unknown / len(events)
    unknown_split = classify_unknown(events)
    attribution_failure_ratio = unknown_split["attribution_failure"] / len(events)
    third_party_ratio = unknown_split["third_party"] / len(events)
    no_target_ratio = unknown_split["no_target"] / len(events)

    latency = latency_stats(events)
    latency_per_event = latency_by_event(events)

    # The catalog must match the event filters, or every skill they excluded reads as never-fired.
    catalog = scan_skill_catalog()
    if args.plugin != "all":
        catalog = [s for s in catalog if s.startswith(args.plugin + ":")]
    if args.event not in ("all", "skill_invoke"):
        catalog = []
    lifecycle = skill_lifecycle_view(events, catalog=catalog, since_days=since_days)
    rule_fire_counts = rule_fire_view(events)
    token_cost = token_cost_view(events)
    delegation = agent_spawn_distribution_view(events)

    if args.format == "json":
        payload = {
            "total": len(events),
            "since": args.since,
            "outcomes": dict(outcomes),
            # #491: liveness events (rule_fire) never appear in `outcomes` above —
            # they get their own line here so a reader can't misread "fired" as a
            # normal outcome share. Always an object; by_event is empty when
            # nothing fired this window (never omitted/null).
            "liveness": {
                "total": len(liveness_events),
                "by_event": dict(liveness_by_event),
            },
            "top_includes_liveness": args.top_include_liveness,
            "plugin_unknown_ratio": round(unknown_ratio, 4),
            "plugin_unknown": {
                "ratio": round(unknown_ratio, 4),
                # All three ratios below are of TOTAL events (so they sum to
                # `ratio`), not of the unknown subset. `total_unknown` is carried
                # so a consumer can recover the other denominator instead of
                # having to back it out of a rounded ratio.
                "total_unknown": unknown_split["total_unknown"],
                "attribution_failure": unknown_split["attribution_failure"],
                "attribution_failure_ratio": round(attribution_failure_ratio, 4),
                "third_party": unknown_split["third_party"],
                "third_party_ratio": round(third_party_ratio, 4),
                "no_target": unknown_split["no_target"],
                "no_target_ratio": round(no_target_ratio, 4),
            },
            "latency": (
                {
                    "count": latency["count"],
                    "p50_ms": round(latency["p50"], 1),
                    "p95_ms": round(latency["p95"], 1),
                }
                if latency is not None
                else None
            ),
            "latency_by_event": {
                ev_type: {
                    "count": s["count"],
                    "p50_ms": round(s["p50"], 1),
                    "p95_ms": round(s["p95"], 1),
                }
                for ev_type, s in sorted(latency_per_event.items())
            },
            "top": [
                {"plugin": plg, "event": ev, "name": nm, "count": c}
                for (plg, ev, nm), c in counts.most_common(args.top)
            ],
            "lifecycle": {
                "caveat": lifecycle["caveat"],
                "never_fired": lifecycle["never_fired"],
                # #210 N1: never_fired is window-bounded; the label disambiguates
                # "absolutely never" (--since=all) from "no events in this window".
                "never_fired_label": (
                    "never-fired" if since_days is None
                    else f"no events in {args.since} window"
                ),
                "stale": lifecycle["stale"],
                "stale_note": lifecycle["stale_note"],
                "bottom": [
                    {"skill": s, "count": c} for s, c in lifecycle["bottom"]
                ],
                "guide": lifecycle["guide"],
            },
            # Rule-fire liveness: per-rule_id fire counts (enforcement, NOT compliance).
            # 0-fire rules are absent by construction (see _RULE_FIRE_CAVEAT); the caveat
            # ships alongside so a consumer never reads a fire count as an adherence rate.
            "rule_fire": rule_fire_counts,
            "rule_fire_caveat": _RULE_FIRE_CAVEAT if rule_fire_counts else None,
            # Token/cost view: token counts always present when any token data exists;
            # cost is null (with a reason) when no event could be priced. See
            # _COST_CAVEAT for why token-count share and cost share diverge.
            "token_cost": {
                "tokens": token_cost["tokens"],
                "cost": (
                    {k: round(v, 4) for k, v in token_cost["cost"].items()}
                    if token_cost["cost"] is not None else None
                ),
                "cost_omitted_reason": (
                    None if token_cost["cost"] is not None
                    else "priced 이벤트 0건 (model 없음·미등록 또는 비용 미확정: "
                         f"{', '.join(token_cost['unpriced_models']) or '해당 없음'})"
                ),
                "excluded_events": token_cost["excluded_events"],
                "unpriced_models": token_cost["unpriced_models"],
                "exclusion_reasons": token_cost["exclusion_reasons"],
            } if sum(token_cost["tokens"].values()) else None,
            "token_cost_caveat": _COST_CAVEAT if sum(token_cost["tokens"].values()) else None,
            "delegation": (
                {
                    "total": delegation["total"],
                    "specialized": delegation["specialized"],
                    "general_purpose": {
                        "count": delegation["general_purpose"]["count"],
                        "ratio": round(delegation["general_purpose"]["ratio"], 4),
                    },
                    "unspecified": {
                        "count": delegation["unspecified"]["count"],
                        "ratio": round(delegation["unspecified"]["ratio"], 4),
                    },
                }
                if delegation is not None else None
            ),
            "delegation_caveat": _DELEGATION_CAVEAT if delegation is not None else None,
        }
        print(json.dumps(payload, indent=2))
        return 0

    print(f"Total events: {len(events)} (since={args.since})")
    print(f"Outcomes: {dict(outcomes)}")
    # #491: liveness (rule_fire) is deliberately excluded from Outcomes above —
    # printed as its own line so it stays visible without dominating the mix.
    if liveness_events:
        print(f"Liveness (enforcement heartbeat, excluded from Outcomes above): "
              f"{len(liveness_events)} {dict(liveness_by_event)}")
    print(f"plugin=unknown ratio: {unknown_ratio:.1%} "
          f"(attribution failure: {attribution_failure_ratio:.1%}, "
          f"third party: {third_party_ratio:.1%}, "
          f"no attribution target: {no_target_ratio:.1%})")
    print()
    print("Latency p50/p95 (events with duration_ms only):")
    if latency is None:
        print("  (no events carry meta.duration_ms — nothing to report)")
    else:
        print(
            f"  n={latency['count']}  "
            f"p50={latency['p50']:.0f}ms  p95={latency['p95']:.0f}ms"
        )
        print("  by event type:")
        max_width = max((len(k) for k in latency_per_event), default=14)
        for ev_type, s in sorted(latency_per_event.items()):
            print(
                f"    {ev_type:<{max_width}} "
                f"n={s['count']:<4} "
                f"p50={s['p50']:.0f}ms  p95={s['p95']:.0f}ms"
            )
    print()
    if args.top_include_liveness:
        print(f"Top {args.top} (liveness events included, --top-include-liveness):")
    else:
        print(f"Top {args.top} (liveness events excluded — see --top-include-liveness):")
    for (plg, ev, nm), c in counts.most_common(args.top):
        label = f"{plg}:{ev}" + (f" ({nm})" if nm else "")
        print(f"  {c:>5}  {label}")
    print()
    print(f"Skill lifecycle ({lifecycle['caveat']}):")
    # #210 N1: "never-fired" is window-bounded — a skill that fired 10d ago still shows
    # under --since=7d. Say so in the label so it is not read as "never, ever fired":
    # only --since=all earns the absolute "never-fired"; a window says "no events in <w>".
    nf_label = "never-fired" if since_days is None else f"no events in {args.since} window"
    if lifecycle["never_fired"]:
        print(f"  {nf_label} ({len(lifecycle['never_fired'])}):")
        for s in lifecycle["never_fired"]:
            print(f"    {s}")
    else:
        print(f"  {nf_label}: (none)")
    if lifecycle["stale"]:
        print(f"  last-used > {_STALE_DAYS}d ({len(lifecycle['stale'])}):")
        for s in lifecycle["stale"]:
            print(f"    {s}")
    else:
        print(f"  last-used > {_STALE_DAYS}d: (none)")
    if lifecycle["stale_note"]:
        print(f"    ({lifecycle['stale_note']})")
    if lifecycle["bottom"]:
        print(f"  bottom-{_BOTTOM_N} (by count):")
        for s, c in lifecycle["bottom"]:
            print(f"    {c:>5}  {s}")
    else:
        print(f"  bottom-{_BOTTOM_N}: (none)")
    print(f"  {lifecycle['guide']}")
    # Rule-fire liveness — only render when something actually fired. The caveat is
    # printed INLINE with the counts (consensus gate G6) so a reader never sees a fire
    # tally without the "liveness != compliance, 0-fire is invisible/ambiguous" warning.
    if rule_fire_counts:
        print()
        print("Rule-fire liveness (enforcement, NOT compliance):")
        for rid, c in sorted(rule_fire_counts.items(), key=lambda x: (-x[1], x[0])):
            print(f"  {c:>5}  {rid}")
        print(f"  ! {_RULE_FIRE_CAVEAT}")
    if delegation is not None:
        print()
        print("Agent delegation distribution (agent_spawn, #706 후속):")
        print(f"  total={delegation['total']}")
        gp = delegation["general_purpose"]
        up = delegation["unspecified"]
        print(f"  general-purpose : {gp['count']:>5}  ({gp['ratio']:.1%})")
        print(f"    of which no subagent_type given: {up['count']:>5}  ({up['ratio']:.1%} of total)")
        if delegation["specialized"]:
            print("  specialized agents:")
            for name, c in sorted(delegation["specialized"].items(), key=lambda x: (-x[1], x[0])):
                print(f"    {c:>5}  {name}")
        print(f"  ! {_DELEGATION_CAVEAT}")
    # Token/cost view — only render when some event carries token data. Token counts
    # and cost render SIDE BY SIDE (never one without the other) so the reader sees
    # both rankings on the same rows — showing only tokens is exactly the misreading
    # this view exists to prevent. The caveat prints inline, same pattern as rule-fire.
    total_tokens = sum(token_cost["tokens"].values())
    if total_tokens:
        print()
        print("Token/cost breakdown (종류별 토큰 수 vs 비용):")
        total_cost = sum(token_cost["cost"].values()) if token_cost["cost"] is not None else None
        for kind in ("input", "output", "cache_write", "cache_read"):
            tok = token_cost["tokens"][kind]
            tok_pct = (tok / total_tokens * 100) if total_tokens else 0.0
            if total_cost is not None:
                cost_val = token_cost["cost"][kind]
                cost_pct = (cost_val / total_cost * 100) if total_cost else 0.0
                cost_str = f"${cost_val:.4f} ({cost_pct:5.1f}%)"
            else:
                cost_str = "(생략)"
            print(f"  {kind:<12} tokens={tok:>10} ({tok_pct:5.1f}%)  cost={cost_str}")
        if token_cost["excluded_events"] and token_cost["cost"] is not None:
            print(
                f"  {'excluded':<12} events={token_cost['excluded_events']:>10}  "
                f"model 없음/미등록/비용 미확정: {', '.join(token_cost['unpriced_models'])}"
            )
        if token_cost["cost"] is None:
            print(
                f"  ! 비용 열 생략: priced 이벤트 0건 (model 없음·미등록 또는 비용 미확정: "
                f"{', '.join(token_cost['unpriced_models']) or '해당 없음'})"
            )
        for model, reason in token_cost["exclusion_reasons"].items():
            if reason != "model 없음 또는 미등록":
                print(f"  ! {model}: {reason}")
        print(f"  ! {_COST_CAVEAT}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
