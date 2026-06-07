---
name: courseware-compile
description: >
  Compile an Anthropic SkillJar course into a canonical on-disk layout (transcripts +
  raw code snippets + manifest.json) by authenticating with the user's local Chrome
  session. Use when the user wants to extract, fetch, download, or "compile" a SkillJar
  course they're enrolled in for note-taking or assignment work. Folds auth into the
  platform adapter; strictly local and read-only.
allowed-tools: Bash, Read, Write, Edit
---

# courseware-compile (Anthropic SkillJar adapter)

Extracts an Anthropic SkillJar course into the **canonical layout** that all downstream
skills (notes, staleness-eval, assignment-refactor) consume. New platforms get a sibling
adapter emitting the same layout; downstream skills never change.

## Canonical output layout
```
<course-dir>/
  manifest.json                   # lessons, ids, types, note-section crosswalk, provenance
  raw/transcripts/NN-slug.md      # chatData note section + code examples per lesson
  raw/assignments/NN-slug/        # .py files extracted from <pre> code blocks per lesson
```

## How to run

1. **Confirm Chrome is logged in.** The user must already be signed into the
   Anthropic SkillJar course in their local Chrome profile. Cookies are decrypted
   locally (gnome-keyring, `Chrome Safe Storage`).

2. **Compile** from any lesson URL in the course:
   ```bash
   python .claude/skills/courseware-compile/compile_skilljar.py \
       https://anthropic.skilljar.com/model-context-protocol-advanced-topics/296349 \
       --out <course-dir>
   ```
   Selective runs: `--what transcripts` | `--what assignments` | `--what manifest`.

3. **Verify**: check `manifest.json` lesson count, that `raw/transcripts/` has one
   file per lesson, and that `raw/assignments/` contains code snippets for video lessons.

## Key facts about the SkillJar platform (encoded in `skilljar_adapter.py`)

### Auth
Chrome v11 cookies → AES key from keyring item exactly `Chrome Safe Storage`;
PBKDF2-SHA1(salt=`saltysalt`, iters=1, 16B); AES-128-CBC, IV=16 spaces.
Copy the Cookies DB before reading (Chrome locks the live file).

### Content sources (discovered by probing)
- **Transcript equivalent**: `window.__chatData['mcp_advanced']` embedded in every lesson page.
  Contains full structured course notes in `<note title="...">...</note>` format.
  8 note sections, one per concept topic. Same content on every page — extract once.
- **Code examples**: `<pre>` tags in concept lesson pages (JW Player type). Roots and some
  other lessons use inline `<code>` tags that are too short to be useful.
- **Concept lessons**: JW Player video (`assetJWPlayerUrl` pattern → `content.jwplatform.com`)
- **Walkthrough lessons**: YouTube embeds (`youtube.com/embed/{id}`). Captions are disabled
  for these videos — no transcript accessible.

### Lesson structure (15 lessons in `model-context-protocol-advanced-topics`)
| # | ID | Title | Type | Notes |
|---|---|---|---|---|
| 01 | 296349 | My Profile | walkthrough | intro page |
| 02 | 296288 | Sampling | video | 3 code blocks |
| 03 | 295172 | Sampling walkthrough | walkthrough | YouTube |
| 04 | 296284 | Log and progress notifications | video | 2 code blocks |
| 05 | 291036 | Notifications walkthrough | walkthrough | YouTube |
| 06 | 296289 | Roots | video | inline code only |
| 07 | 295839 | Roots walkthrough | walkthrough | YouTube |
| 08 | 297276 | Survey | walkthrough | no content |
| 09 | 296290 | JSON message types | video | no code blocks |
| 10 | 296291 | The STDIO transport | video | no code blocks |
| 11 | 296287 | The StreamableHTTP transport | video | no code blocks |
| 12 | 296286 | StreamableHTTP in depth | video | no code blocks |
| 13 | 296285 | State and the StreamableHTTP transport | video | maps to "Stateless HTTP" note |
| 14 | 296301 | Assessment on MCP concepts | walkthrough | no content |
| 15 | 296350 | Wrapping up | walkthrough | YouTube |

### Note-to-lesson matching
The adapter maps note sections to lessons by title fuzzy-match + semantic overrides:
- "State and the StreamableHTTP transport" → "Stateless HTTP" (explicit override)
- Walkthroughs share the note of their corresponding concept lesson

## Boundaries
- Read-only. Never write to the SkillJar platform.
- Faithful extraction only — no transformation here. Notes/refactor are separate skills.
- If auth fails (empty cookies), tell the user to sign in via Chrome first.
