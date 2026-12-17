import re
from datetime import date
from string import punctuation
from urllib.parse import quote

import yaml

ACTIVE_MARKUP = re.compile(
    r"<\s*/?[a-z][a-z0-9-]*(?:\s+[^<>]*?)?\s*/?>"
    r"|!\[|\[[^\n]*?\]\(|^\s*\[[^\n]+\]:"
    r"|^ {0,3}(?:`{3,}|~{3,})",
    re.IGNORECASE | re.MULTILINE,
)
LITERAL_MARKUP = str.maketrans({character: f"&#{ord(character)};" for character in "<[!`~"})
FENCED_BLOCK = re.compile(
    r"^ {0,3}(`{3,}|~{3,})[^\n]*\n(.*?)^ {0,3}\1[ \t]*(?:\n|$)",
    re.MULTILINE | re.DOTALL,
)


def validate_page(page: dict) -> dict:
    if (
        not isinstance(page, dict)
        or any(not isinstance(page.get(key), str) for key in ("title", "date", "markdown"))
        or not isinstance(page.get("tags"), list)
        or any(not isinstance(tag, str) for tag in page["tags"])
    ):
        raise ValueError("Invalid transcription fields.")
    body = page["markdown"].strip()
    wrapper = re.fullmatch(r"```(?:markdown|md)?[ \t]*\n(.*)\n```", body, re.DOTALL | re.IGNORECASE)
    if wrapper:
        body = wrapper[1].strip()
    body = FENCED_BLOCK.sub(
        lambda block: "\n\n" + "\n".join("    " + line for line in block[2].splitlines()) + "\n\n",
        body,
    ).strip("\n")
    body = ACTIVE_MARKUP.sub(lambda match: match[0].translate(LITERAL_MARKUP), body)
    if body.splitlines()[:1] == ["---"]:
        raise ValueError("Unexpected frontmatter in page transcription.")
    if page["date"]:
        parsed = date.fromisoformat(page["date"])
        if parsed.isoformat() != page["date"]:
            raise ValueError("Expected an ISO date in YYYY-MM-DD form.")
    return {**page, "markdown": body}


def assemble_page(parts, number):
    """Combine validated text and internally generated figure paths in reading order."""
    transcriptions = [part for part in parts if isinstance(part, dict)]
    dates = {part["date"] for part in transcriptions if part["date"]}
    markdown = [
        part["markdown"].strip()
        if isinstance(part, dict)
        else f"![{part[0]} from page {number}]({quote(part[1])})"
        for part in parts
    ]
    return {
        "title": next((part["title"] for part in transcriptions if part["title"].strip()), ""),
        "date": dates.pop() if len(dates) == 1 else "",
        "tags": [tag for part in transcriptions for tag in part["tags"]],
        "markdown": "\n\n".join(filter(None, markdown)),
    }


def build_note(
    pages: list[dict],
    stem: str,
    fallback: date,
    digest: str,
    *,
    notebook=None,
    short_title=None,
    page_numbers=None,
    source_name=None,
) -> str:
    title = short_title or next(
        (" ".join(p["title"].split())[:100] for p in pages if p["title"].strip()), stem
    )
    if notebook:
        title = f"{notebook} - {title}"
    dates = {p["date"] for p in pages if p["date"]}
    tags = [re.sub(r"[^\w-]+", "-", notebook.lower()).strip("-_") or "notebook"] if notebook else []
    if tags and not re.search(r"[^\W\d_]", tags[0]):
        tags[0] = f"notebook-{tags[0]}"
    for page in pages:
        for tag in page["tags"]:
            slug = re.sub(r"[^\w/-]+", "-", tag.strip().lower()).strip("-/")
            if re.search(r"[^\W\d_]", slug) and slug not in tags:
                tags.append(slug)
    metadata = {
        "title": title,
        "date": dates.pop() if len(dates) == 1 else fallback.isoformat(),
        "tags": tags[:10],
        "source_sha256": digest,
    }
    if source_name is not None:
        metadata["source_pdf"] = source_name
        metadata["source_pages"] = page_numbers
    frontmatter = yaml.safe_dump(metadata, allow_unicode=True, sort_keys=False).rstrip()
    heading = "".join(
        "\\" + character if character in punctuation else character for character in title
    )
    sections = []
    for number, page in zip(page_numbers or range(1, len(pages) + 1), pages):
        body = page["markdown"].rstrip()
        if body:
            sections.append(f"## Page {number}\n\n{body}")
    parts = [f"---\n{frontmatter}\n---\n# {heading}"]
    return "\n\n".join([*parts, *sections]) + "\n"
