#!/usr/bin/env bash
set -euo pipefail

REPO_URL="https://github.com/amandagmoita/claude-code-content-system.git"
TEMP_DIR=$(mktemp -d)
SKILLS_DIR="$HOME/.claude/skills"
SCRIPTS_DIR="$HOME/ai-content-system/scripts"
OUTPUT_DIR="$HOME/ai-content-system/output"

echo ""
echo "  Claude Code Content System — Installer"
echo "  ======================================="
echo ""

# Clone
echo "  Downloading skills..."
git clone --quiet "$REPO_URL" "$TEMP_DIR/repo"

# Create directories
mkdir -p "$SKILLS_DIR"
mkdir -p "$SCRIPTS_DIR"
mkdir -p "$OUTPUT_DIR/hand-raisers"

# Copy skills
echo "  Installing skills..."
for skill in content-master topic-researcher content-scripting hand-raiser content-pipeline inspiration-library; do
  if [ -d "$TEMP_DIR/repo/skills/$skill" ]; then
    mkdir -p "$SKILLS_DIR/$skill"
    cp "$TEMP_DIR/repo/skills/$skill/skill.md" "$SKILLS_DIR/$skill/skill.md"
    echo "    + $skill"
  elif [ -f "$TEMP_DIR/repo/skills/skill.md" ] && [ "$skill" = "content-master" ]; then
    mkdir -p "$SKILLS_DIR/$skill"
    cp "$TEMP_DIR/repo/skills/skill.md" "$SKILLS_DIR/$skill/skill.md"
    echo "    + $skill (orchestrator)"
  fi
done

# Copy scripts
echo "  Installing supporting scripts..."
for script in last30days.py pdf_generator.py gdocs_push.py gdrive_upload.py gdocs_formatter.py; do
  if [ -f "$TEMP_DIR/repo/scripts/$script" ]; then
    cp "$TEMP_DIR/repo/scripts/$script" "$SCRIPTS_DIR/$script"
    echo "    + $script"
  fi
done

# Cleanup
rm -rf "$TEMP_DIR"

echo ""
echo "  Done! 5 skills installed."
echo ""
echo "  Next steps:"
echo "    1. Open Claude Code"
echo "    2. Type: /content-master"
echo "    3. Start creating content!"
echo ""
echo "  Optional integrations:"
echo "    /notion-setup   — Connect Notion for pipeline management"
echo "    /gdocs-setup    — Connect Google Docs for script storage"
echo ""
