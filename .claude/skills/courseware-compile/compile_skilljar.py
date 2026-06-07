#!/usr/bin/env python3
"""
Compile an Anthropic SkillJar course into the canonical on-disk layout:

    <out>/
      manifest.json
      raw/transcripts/NN-slug.md     # chatData notes + code examples per lesson
      raw/assignments/NN-slug/       # extracted .py code blocks

Usage:
    python compile_skilljar.py <course-url> [--out DIR] [--notes-key KEY]
    python compile_skilljar.py https://anthropic.skilljar.com/model-context-protocol-advanced-topics/296349
"""
import os, sys, json, argparse, datetime

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import skilljar_adapter as sj


def main():
    ap = argparse.ArgumentParser(description="Compile a SkillJar course to canonical layout")
    ap.add_argument("course_url", help="URL of any lesson in the course (used as entry point)")
    ap.add_argument("--out", default=".", help="Output root directory (default: cwd)")
    ap.add_argument("--notes-key", default="mcp_advanced",
                    help="Key in window.__chatData that holds course notes (default: mcp_advanced)")
    ap.add_argument("--what", default="transcripts,assignments,manifest",
                    help="Comma-separated list of what to compile")
    args = ap.parse_args()

    what = set(args.what.split(","))
    out = os.path.abspath(args.out)

    session = sj.make_session()
    print("Fetching course outline...")
    lessons, course_slug = sj.get_course_lessons(session, args.course_url)
    print(f"Course slug: {course_slug}  ({len(lessons)} lessons)")
    for i, l in enumerate(lessons, 1):
        print(f"  {i:2}. {l['id']}  {l['title']}")

    # Fetch all lesson pages (also collects chatData)
    chat_data = {}
    enriched = []
    print("\nFetching lesson pages...")
    for i, lesson in enumerate(lessons, 1):
        print(f"  [{i:2}/{len(lessons)}] {lesson['title']} ({lesson['id']}) ...", end=" ", flush=True)
        try:
            result = sj.fetch_lesson(session, lesson)
            if "_chat_data" in result and not chat_data:
                chat_data = result.pop("_chat_data")
            else:
                result.pop("_chat_data", None)
            enriched.append(result)
            print(f"type={result['type']}  code_blocks={len(result.get('code_snippets', []))}")
        except Exception as e:
            print(f"ERROR: {e}")
            enriched.append(dict(lesson, type="error", code_snippets=[]))

    # Parse chatData notes
    notes = sj.parse_chat_notes(chat_data, args.notes_key)
    print(f"\nChatData notes found: {len(notes)}")
    for title in notes:
        print(f"  - {title}")

    transcript_files = {}
    assignment_counts = {}

    if "transcripts" in what:
        tdir = os.path.join(out, "raw", "transcripts")
        os.makedirs(tdir, exist_ok=True)
        print("\nWriting transcripts...")
        for i, lesson in enumerate(enriched, 1):
            note_title, note_content = sj.match_note(lesson["title"], notes)
            fn = sj.write_transcript(i, lesson, note_title, note_content, tdir)
            transcript_files[lesson["id"]] = fn
            matched = f"matched: '{note_title}'" if note_title else "no match"
            print(f"  {fn}  ({matched})")

    if "assignments" in what:
        adir = os.path.join(out, "raw", "assignments")
        os.makedirs(adir, exist_ok=True)
        print("\nWriting assignments...")
        for i, lesson in enumerate(enriched, 1):
            count = sj.write_assignment(i, lesson, adir)
            if count:
                assignment_counts[lesson["id"]] = count
                slug = sj.slugify(lesson["title"])
                print(f"  {i:02d}-{slug}/  ({count} snippets)")

    if "manifest" in what:
        manifest = {
            "platform": "anthropic-skilljar",
            "course_slug": course_slug,
            "course_url": args.course_url,
            "notes_key": args.notes_key,
            "compiled_at": datetime.datetime.now().isoformat(timespec="seconds"),
            "note_sections": list(notes.keys()),
            "lessons": [
                {
                    "index": i,
                    "id": l["id"],
                    "title": l["title"],
                    "type": l["type"],
                    "url": l["url"],
                    "jw_media_id": l.get("jw_media_id"),
                    "youtube_ids": l.get("youtube_ids", []),
                    "code_snippet_count": len(l.get("code_snippets", [])),
                    "transcript": transcript_files.get(l["id"]),
                }
                for i, l in enumerate(enriched, 1)
            ],
        }
        mpath = os.path.join(out, "manifest.json")
        with open(mpath, "w") as f:
            json.dump(manifest, f, indent=2)
        print(f"\nmanifest.json written ({len(enriched)} lessons)")


if __name__ == "__main__":
    main()
