#!/usr/bin/env python3
"""Render GitHub Release Markdown from an AppStream metainfo XML file."""
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

LANG = "{http://www.w3.org/XML/1998/namespace}lang"
ORDER = ["Added", "Improved", "Fixed", "Removed"]


def text(element):
    return " ".join("".join(element.itertext()).split())


def groups(release):
    found = {}
    description = release.find("description")
    children = [] if description is None else [
        e for e in description if e.get(LANG) is None
    ]
    for n, element in enumerate(children):
        following = children[n + 1] if n + 1 < len(children) else None
        if element.tag == "ul":
            heading = children[n - 1] if n and children[n - 1].tag == "p" else None
            lines = [text(li) for li in element.iter("li") if li.get(LANG) is None]
            found.setdefault("" if heading is None else text(heading), []).extend(lines)
        elif element.tag == "p" and (following is None or following.tag != "ul"):
            found.setdefault("", []).append(text(element))
    return found


def merged(releases):
    found = {}
    for release in releases:
        for heading, lines in groups(release).items():
            found.setdefault(heading, []).extend(lines)
    order = ORDER + [h for h in found if h not in ORDER and h] + [""]
    return [(h, found[h]) for h in order if found.get(h)]


def render_markdown(metainfo_path: Path, version: str) -> str:
    version = version.removeprefix("v")
    releases = ET.parse(metainfo_path).getroot().iter("release")
    base, _, beta = version.partition("-beta.")
    chosen = [
        r for r in releases
        if r.get("version") == version
        or (
            beta
            and r.get("version", "").startswith(f"{base}~beta.")
            and int(r.get("version").rpartition(".")[2]) <= int(beta)
        )
    ]
    if not chosen:
        sys.exit(f"no release {version} in {metainfo_path.name}")
    blocks = []
    for heading, lines in merged(chosen):
        block = "\n".join(f"- {line}" for line in lines)
        blocks.append(f"## {heading}\n\n{block}" if heading else block)
    return "\n\n".join(blocks)


def main():
    if len(sys.argv) != 3:
        sys.exit("usage: render.py <metainfo.xml> <version>")
    print(render_markdown(Path(sys.argv[1]), sys.argv[2]))


if __name__ == "__main__":
    main()
