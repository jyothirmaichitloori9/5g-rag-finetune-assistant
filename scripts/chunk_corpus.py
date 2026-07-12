#!/usr/bin/env python3
"""
chunk_corpus.py

Splits the 6 extracted 3GPP spec text files into clause-level chunks,
ready for embedding + insertion into the Supabase document_chunks table.

Two chunking strategies:
  1. Clause-numbered files (RRC x3, handover, PDU session establishment):
     split on top-level clause number lines (e.g. "5.3.3.1", "6.4.1.4.2").
  2. Annex B (cause values): split on individual "Cause #N – <title>" entries,
     since that's the natural retrieval unit (a single cause code lookup).

Output: data/chunks/chunks.jsonl — one JSON object per line, matching the
document_chunks table schema (minus embedding, which is added later).
"""

import re
import json
from pathlib import Path

RAW_DIR = Path(__file__).parent.parent / "data" / "processed"
OUT_DIR = Path(__file__).parent.parent / "data" / "chunks"
OUT_DIR.mkdir(parents=True, exist_ok=True)

# Regex to strip repeated page header/footer lines that pdftotext -layout
# leaves on every page, e.g.:
# "3GPP TS 24.501 version 17.7.1 Release 17    884    ETSI TS 124 501 V17.7.1 (2022-07)"
PAGE_BOILERPLATE = re.compile(
    r"^3GPP TS .*Release \d+\s+\d+\s+ETSI TS .*\(\d{4}-\d{2}\)\s*$"
)
LONE_ETSI_FOOTER = re.compile(r"^\s*ETSI\s*$")
FORM_FEED = "\x0c"

# Clauses larger than this get further split into paragraph-packed sub-chunks,
# since a single 12,000-token chunk is useless for focused retrieval.
MAX_CHUNK_TOKENS = 500

# Files to process with (source_doc, failure_category, top-level clause prefix)
CLAUSE_FILES = [
    ("rrc_connection_setup_38331_5.3.3.txt", "38331", "rrc_connection_setup", r"5\.3\.3"),
    ("rrc_reestablishment_38331_5.3.7.txt", "38331", "rrc_reestablishment", r"5\.3\.7"),
    ("rrc_connection_release_38331_5.3.8.txt", "38331", "rrc_connection_release", r"5\.3\.8"),
    ("handover_38300_9.2.3.txt", "38300", "handover", r"9\.2\.3"),
    ("pdu_session_establishment_24501_6.4.1.txt", "24501", "pdu_session_establishment", r"6\.4\.1"),
]

ANNEX_FILE = ("cause_values_24501_annexB.txt", "24501", "cause_values_session_mgmt")


def clean_text(raw: str) -> str:
    """Remove form feeds and repeated page header/footer boilerplate lines."""
    lines = raw.replace(FORM_FEED, "\n").split("\n")
    cleaned = [
        ln for ln in lines
        if not PAGE_BOILERPLATE.match(ln.strip())
        and not LONE_ETSI_FOOTER.match(ln)
    ]
    return "\n".join(cleaned)


def approx_token_count(text: str) -> int:
    """Rough token estimate: words * 1.3 (consistent with earlier corpus sizing)."""
    return int(len(text.split()) * 1.3)


def split_oversized(section, title, content, max_tokens=MAX_CHUNK_TOKENS):
    """
    If a clause's content exceeds max_tokens, split it into paragraph-packed
    sub-chunks (never splitting mid-paragraph), tagged section#1, section#2, ...
    Returns a list of (section_label, content) tuples.
    """
    if approx_token_count(content) <= max_tokens:
        return [(section, content)]

    paragraphs = re.split(r"\n\s*\n", content)
    sub_chunks = []
    current = []
    current_tokens = 0

    for para in paragraphs:
        para = para.strip()
        if not para:
            continue
        p_tokens = approx_token_count(para)
        if current and current_tokens + p_tokens > max_tokens:
            sub_chunks.append("\n\n".join(current))
            current = [para]
            current_tokens = p_tokens
        else:
            current.append(para)
            current_tokens += p_tokens
    if current:
        sub_chunks.append("\n\n".join(current))

    # Always repeat the clause header/title at the top of each sub-chunk so
    # each one is self-contained for retrieval (helps grounding/citation).
    labeled = []
    for i, sc in enumerate(sub_chunks, 1):
        label = f"{section}#{i}" if len(sub_chunks) > 1 else section
        labeled.append((label, sc))
    return labeled


def chunk_clause_file(filename, source_doc, failure_category, clause_prefix):
    """Split a clause-numbered file into one chunk per numbered sub-clause."""
    path = RAW_DIR / filename
    text = clean_text(path.read_text(errors="ignore"))
    lines = text.split("\n")

    # Match clause headers like "5.3.3.1" or "5.3.3.1a" at line start,
    # optionally followed by a title, anchored to this file's top-level prefix
    # so we don't accidentally match unrelated numbers elsewhere in the text.
    header_re = re.compile(rf"^({clause_prefix}(?:\.\d+)*[a-z]?)\s+(.*)$")

    chunks = []
    current_section = None
    current_title = None
    current_lines = []

    def flush():
        if current_section is not None and current_lines:
            body = "\n".join(current_lines).strip()
            if body:
                chunks.append({
                    "section": current_section,
                    "title": current_title,
                    "content": body,
                })

    for line in lines:
        m = header_re.match(line.strip())
        if m:
            flush()
            current_section = m.group(1)
            current_title = m.group(2).strip()
            current_lines = [line]
        else:
            if current_section is not None:
                current_lines.append(line)
    flush()

    records = []
    for c in chunks:
        for label, content in split_oversized(c["section"], c["title"], c["content"]):
            if approx_token_count(content) < 10:
                # Header-only clause with no body (all content lives in sub-clauses) — skip.
                continue
            records.append({
                "content": content,
                "source_doc": source_doc,
                "section": label,
                "failure_category": failure_category,
                "token_count": approx_token_count(content),
                "metadata": {"clause_title": c["title"]},
            })
    return records


def chunk_annex_b(filename, source_doc, failure_category):
    """Split Annex B into one chunk per 'Cause #N – <title>' entry."""
    path = RAW_DIR / filename
    text = clean_text(path.read_text(errors="ignore"))
    lines = text.split("\n")

    cause_re = re.compile(r"^Cause #(\d+)\s*[–-]\s*(.+)$")
    subsection_re = re.compile(r"^(B\.\d+)\s+(.*)$")

    chunks = []
    current_cause = None
    current_title = None
    current_subsection = None
    current_lines = []

    def flush():
        if current_cause is not None and current_lines:
            body = "\n".join(current_lines).strip()
            if body:
                chunks.append({
                    "cause": current_cause,
                    "title": current_title,
                    "subsection": current_subsection,
                    "content": body,
                })

    for line in lines:
        sm = subsection_re.match(line.strip())
        if sm:
            current_subsection = f"{sm.group(1)} {sm.group(2).strip()}"
            continue
        cm = cause_re.match(line.strip())
        if cm:
            flush()
            current_cause = cm.group(1)
            current_title = cm.group(2).strip()
            current_lines = [line]
        else:
            if current_cause is not None:
                current_lines.append(line)
    flush()

    records = []
    for c in chunks:
        content = c["content"]
        records.append({
            "content": content,
            "source_doc": source_doc,
            "section": f"Annex B / cause #{c['cause']}",
            "failure_category": failure_category,
            "token_count": approx_token_count(content),
            "metadata": {"cause_title": c["title"], "subsection": c["subsection"]},
        })
    return records


def main():
    all_records = []

    for filename, source_doc, failure_category, prefix in CLAUSE_FILES:
        records = chunk_clause_file(filename, source_doc, failure_category, prefix)
        print(f"{filename}: {len(records)} chunks")
        all_records.extend(records)

    annex_records = chunk_annex_b(*ANNEX_FILE)
    print(f"{ANNEX_FILE[0]}: {len(annex_records)} chunks")
    all_records.extend(annex_records)

    out_path = OUT_DIR / "chunks.jsonl"
    with out_path.open("w", encoding="utf-8") as f:
        for r in all_records:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")

    print(f"\nTotal chunks: {len(all_records)}")
    print(f"Written to: {out_path}")

    # Quick sanity stats
    token_counts = [r["token_count"] for r in all_records]
    print(f"Token count — min: {min(token_counts)}, max: {max(token_counts)}, "
          f"avg: {sum(token_counts)//len(token_counts)}")


if __name__ == "__main__":
    main()
