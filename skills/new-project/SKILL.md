---
name: new-project
description: "Validates the naming convention and suggests names before creating a new project folder. Give it a project name or description; it proposes kebab-case name candidates, checks for conflicts, then creates the folder and a git repository."
license: "Proprietary, personal and internal use (see LICENSE)"
metadata:
  author: "Jay Jung Lim (BuildnWrite)"
  version: "1.0"
  argument-hint: "<project description or name>"
---

<!--
  This file is a reusable template.
  Change the lines marked (Configure) to fit your environment.
  - WORKSPACE: the folder that holds your projects (e.g. ~/Projects, ~/work, ~/dev)
  - Optional steps (.gitignore template, Codex trust) can be deleted entirely if you do not use them.
-->

The user wants to create a new project. Follow the procedure below to help with naming and create the folder.

The workspace folder (WORKSPACE) is assumed to be `~/Projects`. (Configure) If yours differs, replace this path everywhere.

## Naming rules

- **Format**: `kebab-case`: lowercase letters, digits, and hyphens only
- **Banned**: non-ASCII letters, uppercase, underscores (`_`), spaces
- **Active projects**: `~/Projects/<name>/`
- **Experiments and scratch**: prefix with `_scratch-`
- **Archive**: later, rename with the prefix `_archive-<name>/`

## Procedure

### Step 1. Check the current project list
```bash
ls ~/Projects/ | grep -v "^_" | sort
```

### Step 2. Generate name candidates
Based on the user's input (`$ARGUMENTS`):
1. The input converted to kebab-case as is
2. A shorter version
3. A version that makes the domain or purpose clear

Examples:
- Input: "produce price dashboard" -> `price-dashboard`, `agri-price-tracker`, `crop-price-board`
- Input: "investment monitoring bot" -> `invest-monitor`, `stock-alert-bot`, `invest-bot`

### Step 3. Check for conflicts
Check whether a candidate overlaps with or resembles an existing project:
```bash
ls ~/Projects/ | grep -i "<candidate>"
```

If a similar project exists, tell the user and ask: "Is this related to the existing `<similar-project>`? An extension, or separate?"

### Step 4. Confirm and create
When the user confirms a name:
```bash
mkdir ~/Projects/<confirmed-name>
cd ~/Projects/<confirmed-name>
git init -b main
```

#### .gitignore (optional)
Ask the project type and add a suitable `.gitignore`. Without your own templates, GitHub's official collection ([github.com/github/gitignore](https://github.com/github/gitignore)) works as is.
- **Python** -> `Python.gitignore`
- **Node.js** -> `Node.gitignore`
- **Other / unknown** -> start with an empty `.gitignore` and add as needed

#### Initial commit
```bash
git add .gitignore
git commit -m "Initial project setup"
```

Then ask whether these are needed:
- Create a GitHub repo? (`gh repo create <name> --private --source=. --remote=origin`)
- Add a project rules file (`CLAUDE.md`)?
- Add an environment variable starting point (`.env`)?

### Step 5. (Optional) Register the folder as trusted in other CLI agents such as Codex
If you also use Codex CLI, add the new folder to its trust list. (Configure) Delete this step if you do not use it.
```bash
printf '\n[projects."%s/Projects/<confirmed-name>"]\ntrust_level = "trusted"\n' "$HOME" >> ~/.codex/config.toml
```

## Cautions
- Never confirm a name on your own; always get the user's choice
- Before creating the folder, ask "Create it with this name?"
- Do not delete or modify existing projects
