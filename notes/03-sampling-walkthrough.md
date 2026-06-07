---
lesson: 3
slug: "295172"
title: Sampling walkthrough
type: walkthrough
duration_min: null
video_id: null
transcript: raw/transcripts/03-sampling-walkthrough.md
status: notes-baseline

# --- knowledge-graph metadata ---
concepts:
  - sampling
prerequisites:
  - "[[02-sampling]]"
leads_to:
  - "[[04-log-and-progress-notifications]]"
related: []
tags: [sampling, walkthrough, demo]
---

# Lesson 3 — Sampling Walkthrough

> **One-line:** Video walkthrough demonstrating the sampling implementation from [[02-sampling]] in a running MCP server.

This is a YouTube-hosted coding walkthrough (captions unavailable). See [[02-sampling]] for the conceptual notes and code examples — this lesson demonstrates the same code running end-to-end.

## What to look for in the video
- Wiring `sampling_callback` into `ClientSession(sampling_callback=...)`
- Server calling `ctx.session.create_message()` from inside a tool
- The round-trip: server tool → client callback → LLM → result back to tool

## Connections
- ⬅ Implements [[02-sampling]]
- ➡ [[04-log-and-progress-notifications]]
