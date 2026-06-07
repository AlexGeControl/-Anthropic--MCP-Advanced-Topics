#!/usr/bin/env python3
"""
SkillJar adapter for Anthropic Academy courses.

Content extraction strategy (discovered via page probing):
  - Concept lessons: JW Player video + code blocks in <pre> tags + window.__chatData notes
  - Walkthrough lessons: YouTube embeds (captions disabled) — no text to extract
  - Survey/Assessment: no video content
  - window.__chatData['mcp_advanced']: full course notes for all concept topics (same on every page)

Canonical output (consumed by downstream skills):
  raw/transcripts/NN-slug.md  — chatData note section for that lesson
  raw/assignments/NN-slug/    — .py files extracted from <pre> code blocks
  manifest.json
"""
import os, re, json, sqlite3, shutil, tempfile, hashlib, difflib
import requests
from bs4 import BeautifulSoup
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
from cryptography.hazmat.backends import default_backend
import secretstorage

COURSE_BASE = "https://anthropic.skilljar.com"


# ---------------------------------------------------------------------------
# Session with Chrome cookies
# ---------------------------------------------------------------------------

def make_session():
    """Return requests.Session authenticated with Chrome cookies for skilljar.com."""
    def _chrome_key():
        bus = secretstorage.dbus_init()
        col = secretstorage.get_default_collection(bus)
        return next(
            item.get_secret()
            for item in col.get_all_items()
            if item.get_label() == "Chrome Safe Storage"
        )

    raw_key = hashlib.pbkdf2_hmac("sha1", _chrome_key(), b"saltysalt", 1, 16)
    cookie_src = os.path.expanduser("~/.config/google-chrome/Default/Cookies")
    tmp = tempfile.mktemp()
    shutil.copy(cookie_src, tmp)

    session = requests.Session()
    session.headers["User-Agent"] = "Mozilla/5.0"
    try:
        con = sqlite3.connect(tmp)
        rows = con.execute(
            "SELECT host_key, name, encrypted_value, path FROM cookies "
            "WHERE host_key LIKE '%skilljar%'"
        ).fetchall()
        for host, name, enc, path in rows:
            if enc[:3] in (b"v10", b"v11"):
                enc = enc[3:]
            dec = Cipher(
                algorithms.AES(raw_key), modes.CBC(b" " * 16),
                backend=default_backend()
            ).decryptor()
            out = dec.update(enc) + dec.finalize()
            out = out[: -out[-1]]
            try:
                val = out.decode("utf-8")
            except UnicodeDecodeError:
                val = out[32:].decode("utf-8", "replace")
            if val:
                session.cookies.set(name, val, domain=host.lstrip("."), path=path)
        con.close()
    finally:
        os.unlink(tmp)
    return session


# ---------------------------------------------------------------------------
# Course outline
# ---------------------------------------------------------------------------

def get_course_lessons(session, course_url):
    """
    Fetch the course outline page and return ordered list of lessons:
        [{"id": "296288", "title": "Sampling", "url": "https://..."}, ...]
    """
    r = session.get(course_url, timeout=30)
    r.raise_for_status()
    soup = BeautifulSoup(r.text, "html.parser")

    # Extract course slug from URL  (e.g. "model-context-protocol-advanced-topics")
    m = re.search(r"skilljar\.com/([^/]+)/", course_url)
    course_slug = m.group(1) if m else "course"

    pattern = re.compile(rf"/{re.escape(course_slug)}/(\d+)")
    lessons = []
    seen = set()
    for a in soup.find_all("a", href=pattern):
        match = pattern.search(a["href"])
        if not match:
            continue
        lesson_id = match.group(1)
        if lesson_id in seen:
            continue
        seen.add(lesson_id)
        title = a.get_text(strip=True)
        lessons.append({
            "id": lesson_id,
            "title": title,
            "url": f"{COURSE_BASE}/{course_slug}/{lesson_id}",
        })
    return lessons, course_slug


# ---------------------------------------------------------------------------
# Per-lesson page extraction
# ---------------------------------------------------------------------------

def fetch_lesson(session, lesson):
    """Fetch a lesson page and return enriched lesson dict."""
    r = session.get(lesson["url"], timeout=30)
    r.raise_for_status()
    html = r.text
    soup = BeautifulSoup(html, "html.parser")

    result = dict(lesson)

    # --- Detect media type ---
    jw_match = re.search(r'assetJWPlayerUrl["\']?\s*[:=]\s*["\']([^"\']+)', html)
    yt_ids = re.findall(r'youtube(?:\.com|-nocookie\.com)/embed/([A-Za-z0-9_-]+)', html)

    if jw_match:
        result["type"] = "video"
        result["jw_url"] = jw_match.group(1)
        # Extract media ID from URL like: content.jwplatform.com/players/XXXX-YYYY.js
        jw_id_m = re.search(r'/players/([A-Za-z0-9]+)-', result["jw_url"])
        result["jw_media_id"] = jw_id_m.group(1) if jw_id_m else None
    elif yt_ids:
        result["type"] = "walkthrough"
        result["youtube_ids"] = list(dict.fromkeys(yt_ids))  # deduplicated, ordered
    else:
        result["type"] = "reading"

    # --- Extract code blocks ---
    # Strategy: collect <pre> blocks first, then standalone <code> blocks
    # (some lessons use <code> without a <pre> wrapper)
    code_snippets = []
    seen_code = set()

    for pre in soup.find_all("pre"):
        code_tag = pre.find("code")
        text = (code_tag.get_text() if code_tag else pre.get_text()).strip()
        if not text or len(text) < 20:
            continue
        lang = ""
        if code_tag:
            cls = " ".join(code_tag.get("class", []))
            lang_m = re.search(r'language-(\w+)', cls)
            lang = lang_m.group(1) if lang_m else ""
        key = text[:80]
        if key not in seen_code:
            seen_code.add(key)
            code_snippets.append({"lang": lang or "python", "code": text})

    # Standalone <code> tags (not inside <pre>) that look like multi-line code blocks
    for code_tag in soup.find_all("code"):
        if code_tag.parent and code_tag.parent.name == "pre":
            continue  # already handled above
        text = code_tag.get_text().strip()
        if not text or len(text) < 40 or "\n" not in text:
            continue  # skip inline snippets
        key = text[:80]
        if key in seen_code:
            continue
        seen_code.add(key)
        cls = " ".join(code_tag.get("class", []))
        lang_m = re.search(r'language-(\w+)', cls)
        lang = lang_m.group(1) if lang_m else "python"
        code_snippets.append({"lang": lang, "code": text})

    result["code_snippets"] = code_snippets

    # --- Extract chatData notes (same on every page — grab once per run) ---
    chat_m = re.search(r'window\.__chatData\s*=\s*(\{.*?\});\s*\n', html, re.DOTALL)
    if chat_m:
        try:
            chat = json.loads(chat_m.group(1))
            result["_chat_data"] = chat
        except json.JSONDecodeError:
            pass

    return result


# ---------------------------------------------------------------------------
# chatData notes parsing
# ---------------------------------------------------------------------------

def parse_chat_notes(chat_data, notes_key="mcp_advanced"):
    """
    Parse window.__chatData[notes_key] → OrderedDict {note_title: note_content_str}
    """
    raw = chat_data.get(notes_key, "")
    notes = {}
    for m in re.finditer(r'<note title="([^"]+)">(.*?)</note>', raw, re.DOTALL):
        notes[m.group(1)] = m.group(2).strip()
    return notes


def match_note(lesson_title, notes):
    """
    Find the best-matching note title for a lesson title.
    Returns (note_title, note_content) or (None, None).
    """
    if not notes:
        return None, None

    lesson_lower = lesson_title.lower()
    note_keys = list(notes.keys())

    # Exact match
    for k in note_keys:
        if k.lower() == lesson_lower:
            return k, notes[k]

    # Semantic overrides for titles whose meaning diverges from their wording
    # "State and the StreamableHTTP transport" → "Stateless HTTP"
    if "state" in lesson_lower and "streamablehttp" in lesson_lower.replace(" ", ""):
        for k in note_keys:
            if "stateless" in k.lower():
                return k, notes[k]

    # Fuzzy match (higher cutoff to avoid spurious matches like "wrapping up" → "sampling")
    matches = difflib.get_close_matches(lesson_lower, [k.lower() for k in note_keys], n=1, cutoff=0.55)
    if matches:
        for k in note_keys:
            if k.lower() == matches[0]:
                return k, notes[k]

    # Keyword overlap — require at least 2 meaningful words in common
    # (skip stop words that inflate false overlaps)
    STOP = {"the", "a", "an", "and", "of", "in", "on", "for", "to", "with", "at"}
    lesson_words = set(lesson_lower.split()) - STOP
    best_score, best_key = 0, None
    for k in note_keys:
        note_words = set(k.lower().split()) - STOP
        score = len(lesson_words & note_words)
        if score > best_score:
            best_score, best_key = score, k
    if best_score >= 2:
        return best_key, notes[best_key]

    return None, None


# ---------------------------------------------------------------------------
# Output writers
# ---------------------------------------------------------------------------

def slugify(s):
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")


def write_transcript(lesson_index, lesson, note_title, note_content, outdir):
    """Write the note content as a transcript markdown file."""
    slug = slugify(lesson["title"])
    fn = f"{lesson_index:02d}-{slug}.md"
    path = os.path.join(outdir, fn)

    with open(path, "w") as f:
        f.write(f"# Lesson {lesson_index}: {lesson['title']}\n\n")
        meta_parts = [
            f"lesson_id: {lesson['id']}",
            f"type: {lesson['type']}",
        ]
        if lesson.get("jw_media_id"):
            meta_parts.append(f"jw_media_id: {lesson['jw_media_id']}")
        f.write("_" + " · ".join(meta_parts) + "_\n\n")

        if note_content:
            f.write(f"## Notes: {note_title}\n\n")
            # Convert the plain-text notes to readable markdown
            for line in note_content.split("\n"):
                line = line.strip()
                if not line:
                    f.write("\n")
                elif line.startswith("- "):
                    f.write(f"{line}\n")
                elif "=" in line and not line.startswith(" "):
                    # "Key = value" lines → bold definition
                    parts = line.split("=", 1)
                    f.write(f"**{parts[0].strip()}**: {parts[1].strip()}\n\n")
                else:
                    f.write(f"{line}\n\n")
        else:
            f.write("_No notes available for this lesson._\n")

        if lesson.get("code_snippets"):
            f.write("\n## Code Examples\n\n")
            for i, snip in enumerate(lesson["code_snippets"], 1):
                f.write(f"### Example {i}\n\n")
                f.write(f"```{snip['lang']}\n{snip['code']}\n```\n\n")

        if lesson.get("youtube_ids"):
            f.write("\n## Walkthrough Videos\n\n")
            for vid in lesson["youtube_ids"]:
                f.write(f"- https://www.youtube.com/watch?v={vid}\n")

    return fn


def write_assignment(lesson_index, lesson, outdir):
    """Write code snippets as .py files under raw/assignments/NN-slug/."""
    if not lesson.get("code_snippets"):
        return 0
    slug = slugify(lesson["title"])
    lesson_dir = os.path.join(outdir, f"{lesson_index:02d}-{slug}")
    os.makedirs(lesson_dir, exist_ok=True)
    for i, snip in enumerate(lesson["code_snippets"], 1):
        fn = f"{i:02d}_example.py"
        with open(os.path.join(lesson_dir, fn), "w") as f:
            f.write(snip["code"] + "\n")
    return len(lesson["code_snippets"])
