"""Render the Computer Science microsite from its localized static sources."""
import html
import json
from pathlib import Path
import re
import shutil


def build_computer_science(source: Path, output: Path, locales):
    settings = json.loads((source / "computer-science-store.json").read_text())
    state = settings["state"]
    if state not in {"prelaunch", "public"}:
        raise ValueError(f"Unknown Computer Science store state: {state}")
    if settings["appStoreURL"] != "https://apps.apple.com/app/id6841535204":
        raise ValueError("Unexpected Computer Science App Store listing")
    site = output / "computer-science"
    shutil.copytree(source / "computer-science", site, dirs_exist_ok=True)
    if state == "prelaunch":
        return

    for locale in locales:
        page = site / locale["path"] / "index.html"
        content = page.read_text()
        label = re.search(r'data-store-label="([^"]+)"', content)
        if not label or content.count('data-store-state="prelaunch"') != 1:
            raise ValueError(f"Missing source availability marker in {page}")
        store_label = html.escape(html.unescape(label[1]))
        cta = f'<a class="practice-store" data-cs-store-link href="{settings["appStoreURL"]}">{store_label}</a>'
        content, count = re.subn(r'<!-- cs-store:(?:hero|card|practice) -->.*?<!-- /cs-store -->', lambda _: cta, content, flags=re.S)
        if count != 5:
            raise ValueError(f"Expected five store placements in {page}")
        page.write_text(content.replace('data-store-state="prelaunch"', 'data-store-state="public"'))
