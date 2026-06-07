---
lesson: 5
slug: "291036"
title: Notifications walkthrough
type: walkthrough
duration_min: null
video_id: null
transcript: raw/transcripts/05-notifications-walkthrough.md
status: notes-baseline

# --- knowledge-graph metadata ---
concepts:
  - mcp-notifications
prerequisites:
  - "[[04-log-and-progress-notifications]]"
leads_to:
  - "[[06-roots]]"
related: []
tags: [notifications, walkthrough, demo]
---

# Lesson 5 — Notifications Walkthrough

> **One-line:** Video walkthrough demonstrating log and progress notifications from [[04-log-and-progress-notifications]] in a running MCP setup.

YouTube-hosted walkthrough (captions unavailable). See [[04-log-and-progress-notifications]] for concepts and code.

## What to look for in the video
- `context.info()` and `context.report_progress()` calls inside a tool
- Passing `logging_callback` to `ClientSession()`
- Passing `progress_callback` to `session.call_tool()`
- Real-time output appearing during tool execution

## Connections
- ⬅ Implements [[04-log-and-progress-notifications]]
- ➡ [[06-roots]]
