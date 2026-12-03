#!/usr/bin/env python3
"""
Updates the homepage projects in data.json from the local repos.

Per project in data.json:
  "source"       where the project lives, relative to the code folder
                 (the folder that holds this repo), e.g. "pencycle" or
                 "rickvanderwolk.cc/maas". A list is allowed.
  "imageSource"  optional: fixed images in the source, a path or a list,
                 e.g. "assets/preview2-optimized.jpg". A single path
                 becomes the main image, followed by the other README
                 images. Without it, the local images in the source's
                 README.md are used, in order.
  "skipImages"   optional: README images to leave out, as written in the
                 README, e.g. ["assets/preview3-optimized.png"].
  "maxImages"    optional: at most this many images. Default: all.
  "hidden"       optional: true leaves the project off the homepage and
                 gives it no images.

What it sets:
  "years"   the years with commits in the source(s), consecutive years
            joined: "2026", "2024–2026", "2022, 2024–2026". A source that
            was copied or moved says so in one of its first commits
            ("Add copy of https://github.com/.../tree/main/<path>"); the
            years of that origin count too, followed back step by step.
  "images"  copies of the chosen images in assets/images, named
            <name>-preview.<ext>, <name>-preview-2.<ext>, ... The first is
            the main image. Without images in the source, the current
            images stay.

Projects are sorted by their first commit, newest first. Title,
description, links and tags are not touched.

    python3 sync.py            show what would change
    python3 sync.py --write    write data.json and copy the images
    --verbose                  also show which origins were followed
"""

import filecmp
import json
import os
import re
import shutil
import struct
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
CODE = os.environ.get("CODE_DIR", os.path.dirname(HERE))
DATA = os.path.join(HERE, "data.json")
IMAGES = "assets/images"
IMAGE_TYPES = (".png", ".jpg", ".jpeg", ".gif", ".webp")


def sources(project):
    s = project.get("source") or []
    return [s] if isinstance(s, str) else s


def git(location, *args):
    """git log for a location "repo/sub/path" in the code folder. Works for
    paths that no longer exist, as long as the repo does."""
    repo, _, rel = location.strip("/").partition("/")
    if not os.path.isdir(os.path.join(CODE, repo, ".git")):
        return ""
    return subprocess.run(["git", "-C", os.path.join(CODE, repo), "log", *args, "--", rel or "."],
                          capture_output=True, text=True).stdout


def commit_dates(location):
    return git(location, "--format=%as").split()


# A project that was copied or moved usually says so in one of its first
# commits: "Add copy of https://github.com/<owner>/<repo>/tree/main/<path>".
COPIED = re.compile(
    r"(?:cop(?:y|ied)(?:\s+project)?\s+(?:of|from)|mov(?:e|ed)\s+from|based on copy of)"
    r"\s*\(?\s*https://github\.com/([\w.-]+/[\w.-]+?)(?:\.git)?"
    r"(?:/(?:tree|blob)/[\w.-]+/([^\s)]+))?(?=[\s)/]|$)", re.I)
FIRST_COMMITS = 5


def local_repos():
    """GitHub "owner/repo" -> local folder name, from each repo's origin."""
    found = {}
    for name in os.listdir(CODE):
        if os.path.isdir(os.path.join(CODE, name, ".git")):
            url = subprocess.run(["git", "-C", os.path.join(CODE, name), "remote", "get-url", "origin"],
                                 capture_output=True, text=True).stdout.strip()
            m = re.search(r"github\.com[:/]([\w.-]+/[\w.-]+?)(?:\.git)?$", url)
            if m:
                found[m.group(1).lower()] = name
    return found


REPOS = None


def origins(location):
    """Where this location was copied or moved from, as local locations."""
    global REPOS
    REPOS = REPOS if REPOS is not None else local_repos()
    messages = git(location, "--reverse", "--format=%B%x00").split("\0")[:FIRST_COMMITS]
    found = []
    for m in COPIED.finditer("\n".join(messages)):
        repo = REPOS.get(m.group(1).lower())
        if not repo:
            continue
        if m.group(2):
            found.append(f"{repo}/{m.group(2).rstrip('/')}")
            continue
        # A link to a whole repo: the folder with the same name in it, if
        # there is one (a project moved out of a collection), otherwise the
        # whole repo, unless that repo is a collection of many projects.
        same = os.path.join(CODE, repo, os.path.basename(location.rstrip("/")))
        if os.path.exists(same) and os.path.basename(location) != repo:
            found.append(f"{repo}/{os.path.basename(location)}")
        elif not repo.startswith("garage") and repo != os.path.basename(HERE):
            found.append(repo)
    return [f for f in found if f.strip("/") != location.strip("/")]


def history(location, seen=None):
    """All commit dates of a location and of where it came from, and the
    chain of origins that was followed."""
    seen = seen if seen is not None else set()
    if location in seen or len(seen) > 10:
        return [], []
    seen.add(location)
    dates, chain = commit_dates(location), []
    for origin in origins(location):
        d, c = history(origin, seen)
        if d:
            dates += d
            chain += [origin] + c
    return dates, chain


def years_text(dates):
    years = sorted({int(d[:4]) for d in dates})
    parts, start = [], None
    for i, y in enumerate(years):
        start = y if start is None else start
        if i + 1 == len(years) or years[i + 1] != y + 1:
            parts.append(str(y) if start == y else f"{start}–{y}")
            start = None
    return ", ".join(parts)


def image_size(path):
    """(width, height) of a PNG, JPEG, GIF or WebP, read from its header."""
    with open(path, "rb") as f:
        head = f.read(32)
        if head[:8] == b"\x89PNG\r\n\x1a\n":
            return struct.unpack(">II", head[16:24])
        if head[:6] in (b"GIF87a", b"GIF89a"):
            return struct.unpack("<HH", head[6:10])
        if head[:4] == b"RIFF" and head[8:12] == b"WEBP":
            kind = head[12:16]
            if kind == b"VP8X":
                return (int.from_bytes(head[24:27], "little") + 1,
                        int.from_bytes(head[27:30], "little") + 1)
            if kind == b"VP8L":
                b = int.from_bytes(head[21:25], "little")
                return (b & 0x3FFF) + 1, ((b >> 14) & 0x3FFF) + 1
            f.seek(26)
            w, h = struct.unpack("<HH", f.read(4))
            return w & 0x3FFF, h & 0x3FFF
        if head[:2] == b"\xff\xd8":
            f.seek(2)
            while True:
                marker, length = struct.unpack(">2sH", f.read(4))
                if marker[1] in (0xC0, 0xC1, 0xC2, 0xC3, 0xC5, 0xC6, 0xC7,
                                 0xC9, 0xCA, 0xCB, 0xCD, 0xCE, 0xCF):
                    h, w = struct.unpack(">xHH", f.read(5))
                    return w, h
                f.seek(length - 2, 1)
    return None


def readme_images(source):
    """The local images in the README, in order, as paths relative to the source."""
    readme = os.path.join(CODE, source, "README.md")
    try:
        text = open(readme, encoding="utf-8").read()
    except OSError:
        return []
    found = []
    for m in re.finditer(r'!\[[^\]]*\]\(([^)\s]+)|<img[^>]+src="([^"]+)"', text):
        src = m.group(1) or m.group(2)
        if re.match(r"[a-z]+:", src) or not src.lower().endswith(IMAGE_TYPES):
            continue
        if src not in found and os.path.isfile(os.path.join(CODE, source, src)):
            found.append(src)
    return found


def chosen_images(project, source):
    pinned = project.get("imageSource")
    if isinstance(pinned, list):
        return pinned
    skip = set(project.get("skipImages") or [])
    found = [f for f in readme_images(source) if f not in skip]
    if pinned:
        found = [pinned] + [f for f in found if f != pinned]
    limit = project.get("maxImages")
    return found[:limit] if limit else found


def main():
    write = "--write" in sys.argv
    data = json.load(open(DATA, encoding="utf-8"))
    changes, copies = [], []

    for p in data["projects"]:
        srcs = sources(p)
        if not srcs:
            continue
        dates, chain = [], []
        for s in srcs:
            d, c = history(s)
            dates += d
            chain += c
        if chain and "--verbose" in sys.argv:
            changes.append(f"{p['title']}: also counts {', '.join(chain)}")
        p["_first"] = min(dates) if dates else ""
        years = years_text(dates)
        if years and years != p.get("years"):
            changes.append(f"{p['title']}: years {p.get('years')!r} -> {years!r}")
            p["years"] = years

        name = os.path.basename(srcs[0].rstrip("/"))
        targets, origin_of = [], {}
        # A hidden project gets no images: nothing of it is published until
        # "hidden" is removed.
        for rel in [] if p.get("hidden") else chosen_images(p, srcs[0]):
            src = os.path.join(CODE, srcs[0], rel)
            if not os.path.isfile(src):
                changes.append(f"{p['title']}: image not found: {srcs[0]}/{rel}")
                continue
            suffix = "" if not targets else f"-{len(targets) + 1}"
            target = f"{IMAGES}/{name}-preview{suffix}{os.path.splitext(rel)[1].lower()}"
            dest = os.path.join(HERE, target)
            if not os.path.isfile(dest) or not filecmp.cmp(src, dest, shallow=False):
                copies.append((src, dest))
                changes.append(f"{p['title']}: {target} <- {srcs[0]}/{rel}")
            targets.append(target)
            origin_of[target] = src
        if (targets or p.get("hidden")) and targets != p.get("images"):
            changes.append(f"{p['title']}: images {p.get('images')} -> {targets}")
            p["images"] = targets

        # Width and height per image, so the page can show them side by side
        # at the same height, each as wide as its own proportions.
        sizes = []
        for target in p.get("images", []):
            path = origin_of.get(target) or os.path.join(HERE, target)
            size = image_size(path) if os.path.isfile(path) else None
            sizes.append(list(size) if size else None)
        if sizes != p.get("imageSizes"):
            changes.append(f"{p['title']}: sizes {sizes}")
            p["imageSizes"] = sizes

    old_order = [p["title"] for p in data["projects"]]
    data["projects"].sort(key=lambda p: p.get("_first", ""), reverse=True)
    if [p["title"] for p in data["projects"]] != old_order:
        changes.append("order: " + ", ".join(p["title"] for p in data["projects"]))
    for p in data["projects"]:
        p.pop("_first", None)

    print("\n".join(changes) or "Nothing to change.")
    if not write:
        if changes:
            print("\nDry run. Run with --write to apply.")
        return
    for src, dest in copies:
        shutil.copyfile(src, dest)
    with open(DATA, "w", encoding="utf-8") as f:
        f.write(json.dumps(data, ensure_ascii=False, indent=4) + "\n")


if __name__ == "__main__":
    main()
