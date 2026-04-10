# Claude Code Content System

5 Claude Code skills that automate your entire content production workflow — from topic research to published scripts with lead magnets.

**8 hours of manual work → 30 minutes.**

## What's Inside

| # | Skill | What It Does |
|---|---|---|
| 1 | **Topic Researcher** | Finds viral content ideas scored by outlier potential using Reddit, X, and web data |
| 2 | **Content Scripting** | Writes full short-form video scripts with 3 hook variations, 12-point outlier checklist, and series groupings |
| 3 | **Hand Raiser** | Auto-generates PDF lead magnets (guides, cheatsheets, checklists) for every script + landing pages |
| 4 | **Content Pipeline** | Manages statuses, metrics, posting calendar. Pushes to Google Docs + Notion automatically |
| 5 | **Inspiration Library** | Saves and scores reference content so each new batch is better than the last |

Plus **Content Master** — the orchestrator skill that chains everything together with natural language.

## Quick Install

### Option 1: Auto-install script

```bash
# Run from your terminal
curl -fsSL https://raw.githubusercontent.com/amandagmoita/claude-code-content-system/master/install.sh | bash
```

### Option 2: Manual install

```bash
# 1. Clone the repo
git clone https://github.com/amandagmoita/claude-code-content-system.git

# 2. Copy skills to Claude Code
cp -r claude-code-content-system/skills/* ~/.claude/skills/

# 3. Copy supporting scripts
mkdir -p ~/ai-content-system/scripts
cp claude-code-content-system/scripts/* ~/ai-content-system/scripts/

# 4. Done! Open Claude Code and type:
# /content-master
```

## Setup Integrations (Optional)

The skills work standalone, but connecting Notion + Google Docs unlocks the full pipeline.

### Notion (Script Library + Inspiration Library)
```
/notion-setup
```
Creates the databases automatically.

### Google Docs (Script Storage)
```
/gdocs-setup
```
Connects the Google Docs API for auto-pushing scripts.

## How to Use

Once installed, just talk to Claude Code naturally:

```
/content-master research AI automation for small business owners
```

Or chain everything:

```
/content-master full batch on Claude Code tips for beginners
```

Or use individual skills:

```
/topic-researcher find topics about productivity
/content-scripting write 10 scripts about AI scheduling
/content-pipeline what needs filming?
```

## File Structure

```
~/.claude/skills/
  content-master/skill.md      # Orchestrator — chains all skills
  topic-researcher/skill.md    # Finds viral content ideas
  content-scripting/skill.md   # Writes video scripts
  hand-raiser/skill.md         # Generates PDF lead magnets
  content-pipeline/skill.md    # Manages production pipeline
  inspiration-library/skill.md # Curates reference content

~/ai-content-system/
  scripts/                     # Supporting Python scripts
    last30days.py              # Research engine
    pdf_generator.py           # PDF renderer
    gdocs_push.py              # Google Docs integration
    gdrive_upload.py           # Google Drive upload
    gdocs_formatter.py         # Doc formatting
  output/                      # Generated content goes here
```

## Requirements

- [Claude Code](https://claude.ai/claude-code) (CLI or Desktop)
- Python 3.10+ (for supporting scripts)
- Node.js 18+ (optional, for landing pages)

## License

MIT

---

Built by [@amfranco.ai](https://instagram.com/amfranco.ai)
