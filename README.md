# Reverse Design Alchemy

[Bahasa Indonesia](README-IND.md) · **English**

A skill for AI agents: build web interfaces from a **design reference** (screenshot/image) or from a **text brief**.

> **Same concept as the reference. Content from your project. Not a copy.**

Version 2.9.0 · [MIT](LICENSE) License · [SKILL.md](skills/reverse-design-alchemy/SKILL.md) format

**Language note:** the skill's instructions, script messages, and file names are written in Indonesian. You can prompt in English and ask your agent to reply in English.

## What it does

- **Dissects the reference**: the layout of each section, colors, corners, shadows, every image (including small ones), and fonts matched by measurement.
- **Translates the concept** into your project's content, with its own design variations.
- **Handles photos**: removes backgrounds when needed, and recognizes one photo split across several frames, or a subject popping out of its frame.
- **Builds multiple pages** from a single reference in a consistent style.
- **Adds detail**: animation, forms that match the theme, word emphasis, and clickable or swipeable photos.
- **Checks the result** with scripts before calling it done.

## Which AI can use it?

The skill is not tied to one AI. It is made of text (`SKILL.md`) and Python scripts. What you get depends on what your AI **can do**:

| Type of AI | Examples | What you get | Install method |
|---|---|---|---|
| Agent that can run commands on your computer | Codex, Cursor, GitHub Copilot, Gemini CLI, Antigravity, OpenCode, Claude Code | Full workflow: measure, build, screenshot, check | A, B, or C |
| Chat app that accepts skill uploads | ChatGPT, Gemini, Claude | Partial: scripts that need a browser or the internet may not run | D |
| Other AI chat without a skill feature | any chatbot that can read files | Manual mode: follows the guide, without script measurements | E |

The full workflow needs an AI that **can see images**. If yours cannot, use brief-first mode (no reference image). All fallback paths are described in [`references/agen.md`](skills/reverse-design-alchemy/references/agen.md).

## Requirements

For the full workflow:

- Python 3.9+ with Pillow, numpy, scipy, Playwright
- Chromium (installed through Playwright)
- Optional: `rembg` (complex photo backgrounds), `cairosvg` (SVG preview), internet access (Google Fonts matching)

## Installation

Pick **one** method.

### All projects or just one?

This applies to methods A and B.

| Choice | The skill works in | Installed to |
|---|---|---|
| Global | Every project on your computer | `.agents/skills/` or `.claude/skills/` in your **home** folder |
| Per project | That project only | `.agents/skills/` or `.claude/skills/` inside the **project** folder |

The skill folder is named `reverse-design-alchemy`.

### A. One command

Requires [Node.js](https://nodejs.org) 22.20 or newer. Uses the [skills CLI](https://github.com/vercel-labs/skills), which supports many agents.

**Per project:** open a terminal in your project folder, then run:

```bash
npx skills add AgiiLSaputra/Reverse-Design-Alchemy
```

**Global:** add `-g`:

```bash
npx skills add AgiiLSaputra/Reverse-Design-Alchemy -g
```

Then choose the agent you use.

### B. Manual clone (no Node.js)

```bash
git clone https://github.com/AgiiLSaputra/Reverse-Design-Alchemy.git
cd Reverse-Design-Alchemy
```

**Global:**

```bash
python skills/reverse-design-alchemy/scripts/pasang.py
```

**Per project:**

```bash
python skills/reverse-design-alchemy/scripts/pasang.py --proyek /path/to/project
```

On Windows, for example `--proyek "D:\web\shop"`. On Linux/macOS use `python3` if `python` is not available.

The script name and flags are Indonesian: `pasang` means install, `--proyek` means project, `--timpa` means overwrite.

The skill is copied to two places:

| Folder | Read by |
|---|---|
| `.agents/skills/` | Codex, Cursor, GitHub Copilot, Gemini CLI, Antigravity, OpenCode |
| `.claude/skills/` | Claude Code |

For Claude Code only, you can also install it as a plugin:

```
/plugin marketplace add AgiiLSaputra/Reverse-Design-Alchemy
/plugin install reverse-design-alchemy@reverse-design-alchemy
```

### C. Agents without a skills folder

This copies the skill into your project and adds a pointer to it in `AGENTS.md`:

```bash
python skills/reverse-design-alchemy/scripts/pasang.py --proyek /path/to/project --target agents --agents-md
```

If your agent uses a different instruction file, copy the added lines from `AGENTS.md` into that file.

### D. Chat apps: ChatGPT, Gemini, Claude

Download `reverse-design-alchemy.zip` from [Releases](https://github.com/AgiiLSaputra/Reverse-Design-Alchemy/releases), then upload it:

| App | Steps | Notes |
|---|---|---|
| ChatGPT | **Plugins** > **Skills** tab > **Add** > **Upload from your computer**. If the zip is rejected, extract it and upload the folder. | Availability depends on your plan and workspace settings ([help](https://help.openai.com/en/articles/20001066-skills-in-chatgpt)) |
| Gemini | Open the skills menu and choose **Upload** ([help](https://support.google.com/gemini?p=pn_skills)) | Age 18+. Scripts cannot access the internet |
| Claude | **Plugins** > **Add** > **Upload plugin** | Turn on **Code execution and file creation** |

App menus change over time. If yours looks different, follow the app's help page.

### E. Other AI without a skill feature

Extract the zip, attach `SKILL.md`, `references/agen.md`, and your reference image, then send:

> Read SKILL.md to the end, then follow the manual mode in agen.md. Reply in English. Build a page from this reference for my project: ...

If the AI asks for other files from `references/` or `assets/`, attach those too.

## Set up the tools (once)

Needed for methods A, B, and C. The easiest way is to ask your agent: *"set up the tools for the reverse-design-alchemy skill"*.

Or do it manually, from the cloned folder:

```bash
python -m pip install -r skills/reverse-design-alchemy/requirements.txt
python -m playwright install chromium
python skills/reverse-design-alchemy/scripts/cek_siap.py
```

## Usage

1. Open your website project folder.
2. Put your reference images in a folder named `referensi/`.
3. Ask:

> Use the reverse-design-alchemy skill to build a home, catalog, and contact page from `referensi/a.png` for my bike shop.

It also works without an image:

> Use the reverse-design-alchemy skill to design a website for my coffee shop. Keep the style warm and simple.

Working notes are saved in your project: `TEMA.md` and the `.tema/` folder.

## Updating

| Installed with | Command |
|---|---|
| skills CLI | `npx skills update` |
| Claude Code plugin | In a terminal: `claude plugin marketplace update reverse-design-alchemy`, then `claude plugin update reverse-design-alchemy@reverse-design-alchemy` |
| Manual clone | `git pull`, then `python skills/reverse-design-alchemy/scripts/pasang.py --timpa` (add `--proyek` for a per-project install) |
| Chat app | Upload the latest zip again |

## Troubleshooting

| Symptom | Fix |
|---|---|
| The skill is not detected | Restart your agent. Make sure the folder is named `reverse-design-alchemy`. |
| `Dilewati, sudah ada` (skipped, already exists) | Add `--timpa`. The old version is backed up automatically. |
| `Jangan jalankan script dari dalam folder skill` (do not run scripts inside the skill folder) | Run the script from your project folder. |
| Chromium is not available | `python -m playwright install chromium` |

## Limitations

- It builds the **interface (front end)** only, with sample data. Login, database, and payments do not work.
- Text, logos, photos, and illustrations from the reference are not copied.
- You remain responsible for your right to use the references and assets.

## Repository layout

```
skills/reverse-design-alchemy/
├── SKILL.md           main rules and workflow
├── references/        guides by topic
├── scripts/           Python scripts for measuring and checking
├── assets/            ready-to-use CSS and JavaScript
└── requirements.txt
.claude-plugin/        optional, for the Claude Code plugin
```

## License

[MIT](LICENSE)
