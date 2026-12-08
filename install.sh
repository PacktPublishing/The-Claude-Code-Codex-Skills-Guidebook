#!/usr/bin/env bash
# install.sh - install the Author's Skill Pack for Claude Code and Codex.
#
#   bash install.sh            # install
#   bash install.sh --dry-run  # show what would happen, change nothing
#
# - Copies each folder in skills/ to ~/.claude/skills/<name> (skipped if that name already exists).
# - Links ~/.agents/skills/<name> -> ~/.claude/skills/<name> so Codex reads the same folder
#   (skipped if the link target already exists, or if the copy was skipped).
# - Copies each file in agents/ to ~/.claude/agents/<name>.md (skipped if it already exists).
# Nothing is overwritten or deleted. macOS and Linux, bash 3.2+.

set -u
DRY=0
case "${1:-}" in
  --dry-run) DRY=1 ;;
  "") ;;
  -h|--help) sed -n '2,12p' "$0"; exit 0 ;;
  *) echo "unknown option: $1 (use --dry-run)"; exit 64 ;;
esac

PACK_DIR="$(cd "$(dirname "$0")" && pwd)"
CLAUDE_SKILLS="$HOME/.claude/skills"
AGENTS_SKILLS="$HOME/.agents/skills"
CLAUDE_AGENTS="$HOME/.claude/agents"

run() { if [ "$DRY" -eq 1 ]; then echo "  [dry-run] $*"; else "$@"; fi; }

[ "$DRY" -eq 1 ] && echo "Dry run: nothing will be changed."
run mkdir -p "$CLAUDE_SKILLS" "$AGENTS_SKILLS" "$CLAUDE_AGENTS"

installed=0; skipped=0; linked=0; link_skipped=0
echo "== Skills -> $CLAUDE_SKILLS (+ link in $AGENTS_SKILLS)"
for src in "$PACK_DIR"/skills/*/; do
  name="$(basename "$src")"
  dst="$CLAUDE_SKILLS/$name"
  if [ -e "$dst" ] || [ -L "$dst" ]; then
    echo "  skip  $name: $dst already exists (not overwritten; link also skipped)"
    skipped=$((skipped + 1))
    continue
  fi
  echo "  copy  $name"
  run cp -R "${src%/}" "$dst"
  installed=$((installed + 1))
  link="$AGENTS_SKILLS/$name"
  if [ -e "$link" ] || [ -L "$link" ]; then
    echo "  skip  link $name: $link already exists"
    link_skipped=$((link_skipped + 1))
  else
    echo "  link  $link -> $dst"
    run ln -s "$dst" "$link"
    linked=$((linked + 1))
  fi
done

a_installed=0; a_skipped=0
echo "== Agents -> $CLAUDE_AGENTS (Claude Code subagents)"
for src in "$PACK_DIR"/agents/*.md; do
  [ -e "$src" ] || continue
  name="$(basename "$src")"
  dst="$CLAUDE_AGENTS/$name"
  if [ -e "$dst" ] || [ -L "$dst" ]; then
    echo "  skip  ${name%.md}: $dst already exists (not overwritten)"
    a_skipped=$((a_skipped + 1))
    continue
  fi
  echo "  copy  ${name%.md}"
  run cp "$src" "$dst"
  a_installed=$((a_installed + 1))
done

echo
echo "Skills: $installed copied, $skipped skipped. Codex links: $linked created, $link_skipped skipped."
echo "Agents: $a_installed copied, $a_skipped skipped."
[ "$DRY" -eq 1 ] && echo "(dry run - run without --dry-run to install)"
echo "Next: open README.md and fill in each skill's 'Configure before first use' table. Restart Claude Code / Codex to load new skills."
