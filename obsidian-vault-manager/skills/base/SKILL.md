---
name: base
description: "Create a new, non-destructive Obsidian Bases (.base) view in the vault under its policy: built-in sources/notes/recent or custom filters with optional sorting, from natural language or --filter/--sort; asks for missing details. Examples: '/base sources', '/base notes', '/base recent', '/base my-clippings --template sources', '/base work --filter track != null', '/base 대기·진행중을 status_since 오름차순으로'"
allowed-tools: Read Write Bash Glob AskUserQuestion
---

Write user-facing output in Korean; if the user writes in English, answer in English.

## Codex Portability

When Codex invokes this skill, read [the portability contract](../../reference/codex-portability.md)
first. Its Codex rules override Claude-only mechanics below; Claude Code ignores this section.

Create a new Obsidian Bases view file at `~/vault/notes/{view-name}.base` for `$ARGUMENTS`.

A `.base` file is a **pure-YAML view definition** (no frontmatter, no Markdown) over note properties. This skill owns vault policy only and creates table views. It is **new-file-only**: never read existing notes or views to infer conditions, edit them, or overwrite them. Read `../../reference/obsidian-bases-schema.md` for the minimal filter syntax (comparison, existence, folder, tag, date, and/or/not, sort) and the confirmed custom examples. Syntax beyond them (other view types, formulas, summaries, grouping) follows the official `obsidian-bases` skill when available; without it, ask the user rather than guess.

## Argument Parsing

Interpret the request as text, never as a shell command (no Bash, `eval`, or shell interpolation of flags):
- `{view-name}` matching `sources`, `notes`, or `recent` selects that built-in.
- `{view-name} --template {sources|notes|recent}` selects a built-in with a custom filename.
- `{view-name} --filter '<expression>' [--sort '<property>:ASC|DESC']` supplies a custom filter and optionally one row-sort key. Quotes delimit the argument; preserve quoted literals inside the expression. Without outer quotes, consume the expression up to the next flag.
- Natural language may supply the same property, condition, comparison value, and sort direction. AskUserQuestion for anything needed to form the condition but missing or ambiguous. Existence tests need no comparison value. If no filter or built-in is given, ask whether to use a built-in or custom conditions; do not invent either.
- Omitted custom sorting means no `sort` key. If sorting is requested, both property and direction are required. Do not guess a date cutoff from “old”: “oldest first by status_since” specifies ASC, not an age threshold.
- Unknown flags/templates, empty values, duplicate flags, malformed expressions/directions, conflicting natural-language/flag conditions, or a built-in name/`--template` combined with `--filter` require AskUserQuestion. For mixed template/filter input, ask whether to combine the template conditions with the filter or use a custom view instead; never choose precedence silently.

## Custom Views

Use only user-supplied or explicitly confirmed conditions. Reference note properties as `note.<key>` or bare `<key>`, never `property.<key>`; names with `-` or spaces need `note["status-since"]`. Keep expressions as YAML strings and escape their YAML quotes without changing the expression. Compose AND/OR from the stated meaning. Place the **whole** custom condition under a global `and` alongside `file.hasProperty("type")`, so an OR branch cannot bypass the guard.

Display `file.name` plus the referenced filter/sort properties, or user-specified columns. Do not add folder restrictions, status values, date cutoffs, missing-property exclusions, or tie-break sorts. Missing sort values follow Obsidian's ordering; disclose that no exclusion was added. Custom `status` values are permitted when supplied by the user; the abolished built-in status machine stays abolished.

## Built-in View Templates

Built-ins follow the source/prose folder split. **Every filter includes `file.hasProperty("type")`**: notes without `type:` stay invisible (type opt-in), for built-ins and custom views alike.

### sources — everything in `sources/` (source text kept as-is)

```yaml
filters:
  and:
    - file.inFolder("sources")
    - file.hasProperty("type")
views:
  - type: table
    name: "Sources"
    order:
      - file.name
      - type
      - created
    sort:
      - property: created
        direction: DESC
```

### notes — everything in `notes/` (prose you wrote), newest first

```yaml
filters:
  and:
    - file.inFolder("notes")
    - file.hasProperty("type")
views:
  - type: table
    name: "Notes"
    order:
      - file.name
      - type
      - tags
      - created
    sort:
      - property: created
        direction: DESC
```

### recent — everything saved lately, across folders

```yaml
filters:
  and:
    - file.hasProperty("type")
views:
  - type: table
    name: "Recent"
    order:
      - file.name
      - type
      - tags
      - created
    sort:
      - property: created
        direction: DESC
```

## Procedure

1. **Resolve request**: Apply Argument Parsing, awaiting required answers. Resolve a view name (ask if absent), filter, displayed columns, and optional sort; then compose the YAML. Preserve built-ins unless an override was explicitly confirmed.

2. **Normalize filename**: `{view-name}` → lowercase kebab-case. Target path: `~/vault/notes/{view-name}.base` (a sub-folder only if the user specifies one; never auto-create sub-folders). Use Glob over `~/vault/notes/*.base`; if the same stem exists, append `-v2`, `-v3`, etc. automatically without asking. Never overwrite an existing `.base`.

3. **Directory validation**: use Bash to run `mkdir -p ~/vault/notes/` before any write.

4. **Check and show plan**: Check the YAML structure, quoted expressions, global type guard, and sort property/direction. Present the actual target path, full `.base` YAML, and a short explanation of included/excluded notes and sorting (including missing values). Use AskUserQuestion and wait for confirmation before writing. No answer means no write.

5. **Create file** (after confirmation): Recheck the target with Glob immediately before Write. A new collision requires a new unique path and renewed confirmation of that path. Write ONLY the new `.base` file.

6. **Output result**: Created path and a reminder to open the `.base` in Obsidian to check rows and sorting. Empty rows may mean no matching data or a property/expression mismatch; do not infer which. File creation alone does not verify rendering: say rendering is unverified unless it was actually observed. No other follow-up questions.
