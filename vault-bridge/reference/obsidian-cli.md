# Obsidian CLI policy

The Obsidian CLI is optional. Never install it from a skill and never require it for correctness; every caller falls back to the manifest, `mdfind`, or `grep` path when it is missing or fails.

Command syntax is not documented here: follow the official obsidian-cli skill or `obsidian help` ([obsidianmd/obsidian-skills](https://github.com/obsidianmd/obsidian-skills)).

## Timeout helper

macOS has no GNU `timeout` by default, so a hard-coded `timeout` is `command not found` there. Detect a helper and run unwrapped when none exists:

```bash
if command -v timeout >/dev/null 2>&1; then OBSIDIAN_TO="timeout"
elif command -v gtimeout >/dev/null 2>&1; then OBSIDIAN_TO="gtimeout"
else OBSIDIAN_TO=""; fi
```

## Rules

1. Skip the CLI when `command -v obsidian` fails. Otherwise the first real call is the probe; there is no separate `obsidian help` check.
2. Run the timeout detection and the call in one Bash invocation (shell variables do not survive between calls), from inside the vault with a 10s cap: `(cd "{vault_root}" && ${OBSIDIAN_TO:+$OBSIDIAN_TO 10} obsidian ...)`. Without `vault=` the CLI targets the vault containing the current directory, else the most recently focused vault. If `vault=<name>` is ever passed, it must be the first parameter or it is ignored.
3. Judge success by output, not exit code: the CLI can exit 0 on failure. Request `format=json` for `search`; fall back when the output is not valid JSON, contains "unable to find Obsidian", or has an error line. A non-zero exit (including timeout 124) also falls back. Before using a returned path, check that `{vault_root}/<path>` exists; drop paths that do not.
4. Do not mention CLI availability to the user unless it changes the outcome.
