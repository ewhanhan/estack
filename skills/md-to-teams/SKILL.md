---
name: md-to-teams
description: >
  INVOKE THIS SKILL when copying Markdown for Microsoft Teams, formatting a
  Teams message, or preparing a reply to paste into a Teams chat. Covers
  md-to-teams (Markdown to a rich-text clipboard, with checks for what Teams
  breaks) and copy-for-teams (the clipboard write it runs).
compatibility: Requires macOS, Python 3 and pandoc 3.8+
license: MIT
metadata:
  author: ewhanhan
  version: '2026.12.22'
---

Run `scripts/md-to-teams <file.md>`, or pipe Markdown into `scripts/md-to-teams -`. It runs `scripts/copy-for-teams` itself.

- It replaces the clipboard. Add `--test` to run the checks without touching it.
- Exit code 5 means Teams would show the message badly. Fix the Markdown it names and rerun.
- If it passes but looks wrong in Teams, fix `scripts/teams-chat.lua`, then convert `assets/sample.md` and have the user paste it to check.
- Don't send the message. The user pastes it.
