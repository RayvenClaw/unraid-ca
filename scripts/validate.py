#!/usr/bin/env python3
"""Checks ca_profile.xml and every template in templates/ before Community Apps sees them.

    python3 scripts/validate.py            # offline checks
    python3 scripts/validate.py --online   # also checks that every icon and screenshot URL answers
"""

import sys
import time
import urllib.error
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CONFIG_ATTRS = ["Name", "Target", "Default", "Mode", "Description", "Type", "Display", "Required", "Mask"]
CONFIG_TYPES = {"Port", "Path", "Variable", "Label", "Device"}
REQUIRED = ["Name", "Repository", "Support", "Project", "Overview", "Category", "Icon"]
SECRET_WORDS = ("SECRET", "PASSWORD", "TOKEN", "API_KEY", "APIKEY")
OWN_FILES = "https://raw.githubusercontent.com/RayvenClaw/unraid-ca/main/"
PICTURES = ("Icon", "Screenshot", "Photo")
TEMPORARY = {408, 425, 429, 500, 502, 503, 504}  # HTTP statuses worth another try
RETRY_DELAYS = (3, 10)  # seconds to wait before the second and the third try

errors: list[str] = []


def fail(where: str, message: str) -> None:
    errors.append(f"{where}: {message}")


def one_text(root: ET.Element, name: str, where: str) -> str:
    found = root.findall(name)
    if len(found) != 1:
        fail(where, f"needs exactly one <{name}>, has {len(found)}")
        return ""
    value = (found[0].text or "").strip()
    if not value:
        fail(where, f"<{name}> is empty")
    return value


def check_profile(path: Path) -> list[str]:
    where = path.name
    root = ET.parse(path).getroot()
    if root.tag != "CommunityApplications":
        fail(where, f"root is <{root.tag}>, not <CommunityApplications>")
    one_text(root, "Profile", where)
    return [e.text.strip() for e in root.iter() if e.tag in PICTURES and e.text]


def check_template(path: Path) -> list[str]:
    where = str(path.relative_to(ROOT))
    root = ET.parse(path).getroot()
    if root.tag != "Container":
        fail(where, f"root is <{root.tag}>, not <Container>")
        return []
    for name in REQUIRED:
        one_text(root, name, where)
    if one_text(root, "Name", where) != path.stem:
        fail(where, "the file name must be the <Name> of the app")
    if (root.findtext("Privileged") or "").strip() != "false":
        fail(where, "<Privileged> must be false")
    for c in root.findall("Config"):
        label = c.get("Name", "?")
        for attr in CONFIG_ATTRS:
            if attr not in c.attrib:
                fail(where, f"Config {label!r} lacks {attr}")
        if c.get("Type") not in CONFIG_TYPES:
            fail(where, f"Config {label!r} has the unknown Type {c.get('Type')!r}")
        if (c.text or "").strip():
            fail(where, f"Config {label!r} holds a value; a published template holds none")
        target = c.get("Target", "").upper()
        if c.get("Type") == "Variable" and any(w in target for w in SECRET_WORDS):
            if c.get("Mask") != "true":
                fail(where, f"Config {label!r} is a secret and must be masked")
            if c.get("Default"):
                fail(where, f"Config {label!r} is a secret and must have no default")
    return [e.text.strip() for e in root.iter() if e.tag in PICTURES and e.text]


def try_url(url: str) -> tuple[str, bool]:
    """Returns what is wrong with the URL ("" if nothing) and whether another try may help."""
    request = urllib.request.Request(url, method="HEAD", headers={"User-Agent": "unraid-ca-validate"})
    try:
        with urllib.request.urlopen(request, timeout=20) as response:
            return ("" if response.status == 200 else f"answers {response.status}"), False
    except urllib.error.HTTPError as e:
        return f"cannot be fetched ({e})", e.code in TEMPORARY
    except Exception as e:  # noqa: BLE001 - any failure is a broken picture
        return f"cannot be fetched ({e})", isinstance(e, OSError)  # OSError: timeout, reset, DNS


def check_urls(urls: list[str]) -> None:
    pending = []
    for url in urls:
        if url.startswith(OWN_FILES):
            # A picture kept here is only online once it is merged, so look for the file itself.
            if not (ROOT / url.removeprefix(OWN_FILES)).is_file():
                fail(url, "is not in this repository")
        elif url.startswith("https://"):
            pending.append(url)
        else:
            fail(url, "is not https")
    # Retries go in rounds, so that many failing URLs share one wait.
    for delay in (*RETRY_DELAYS, None):
        again = []
        for url in pending:
            problem, temporary = try_url(url)
            if temporary and delay is not None:
                print(f"retrying in {delay} s: {url}: {problem}", file=sys.stderr)
                again.append(url)
            elif problem:
                fail(url, problem)
        if not again:
            return
        time.sleep(delay)
        pending = again


def main() -> int:
    pictures = check_profile(ROOT / "ca_profile.xml")
    templates = sorted((ROOT / "templates").glob("*.xml"))
    if not templates:
        fail("templates/", "holds no template")
    for path in templates:
        try:
            pictures += check_template(path)
        except ET.ParseError as e:
            fail(str(path.relative_to(ROOT)), f"is not well-formed XML ({e})")
    if "--online" in sys.argv:
        check_urls(sorted(set(pictures)))
    for e in errors:
        print(f"error: {e}", file=sys.stderr)
    print(f"{len(templates)} template(s) checked, {len(errors)} error(s)")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
