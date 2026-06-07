---
lesson: 7
slug: "295839"
title: Roots walkthrough
type: walkthrough
duration_min: null
video_id: null
transcript: raw/transcripts/07-roots-walkthrough.md
status: notes-baseline

# --- knowledge-graph metadata ---
concepts:
  - mcp-roots
prerequisites:
  - "[[06-roots]]"
leads_to:
  - "[[09-json-message-types]]"
related: []
tags: [roots, walkthrough, demo]
---

# Lesson 7 — Roots Walkthrough

> **One-line:** Video walkthrough demonstrating the roots implementation from [[06-roots]] — client grants a directory, Claude autonomously discovers and converts a file.

YouTube-hosted walkthrough (captions unavailable). See [[06-roots]] for concepts.

## What to look for in the video
- Starting the server with `--roots /path/to/dir` (or equivalent)
- Claude calling `ListRoots` to discover what's available
- Claude calling `ReadDirectory` to find the target file
- `is_path_allowed()` enforcement rejecting out-of-scope paths
- The end-to-end: user says "convert bikin.mp4" → Claude finds it autonomously

## Connections
- ⬅ Implements [[06-roots]]
- ➡ [[09-json-message-types]] (protocol internals)
