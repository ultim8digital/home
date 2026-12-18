"""Localized, static practice cards. All text is escaped before it reaches HTML."""
from html import escape
from pathlib import Path
from urllib.parse import urlencode
import json
import re

ROOT = Path(__file__).resolve().parents[1]
CATALOG = json.loads((ROOT / "src/learning.json").read_text(encoding="utf-8"))
HOME = "https://ultim8digital.github.io/home/"
STUDY = "6836826503"


def store_link(apple_id, campaign):
    if not re.fullmatch(r"\d+", apple_id) or not re.fullmatch(r"[A-Za-z0-9]{1,40}", campaign):
        raise ValueError("Invalid App Store destination")
    query = urlencode(dict(pt="129444097", ct=campaign, mt=8))
    return f"https://apps.apple.com/app/apple-store/id{apple_id}?{query}"


def exercise(key, labels, data):
    question = escape(data["question"])
    detail_id = "solution-" + key
    if key == "economics":
        # Keep the initial solution and explanation available without JavaScript.
        controls = (
            '<div class="oven" data-oven>'
            f'<label for="pies">{escape(data["pies"])} <output for="pies" data-pies>2</output></label>'
            f'<span>{escape(data["bread"])} <output for="pies" data-bread aria-live="polite">8</output></span>'
            '<input type="range" min="0" max="6" step="1" value="2" id="pies" hidden>'
            '</div>'
        )
        solution = ''
    else:
        choices, answer = data["choices"], data["correct"]
        if not (0 <= answer < len(choices) and len(set(choices)) == len(choices)):
            raise ValueError("Invalid exercise " + key)
        # Buttons only appear once their event handlers are installed.
        attrs = escape(json.dumps(choices, ensure_ascii=False))
        direction = 'auto' if key == "computer-science" else 'ltr'
        controls = (
            f'<div data-choices="{attrs}" data-answer="{answer}" data-dir="{direction}" '
            f'data-pass="{escape(labels["correct"])}" data-retry="{escape(labels["retry"])}" '
            f'class="try-options" role="group" aria-labelledby="question-{key}" hidden></div>'
            '<p role="status" aria-atomic="true" class="try-feedback"></p>'
        )
        solution = f'<strong>{escape(data["answer"])}</strong>'
    if data["why"]:
        solution += f'<p>{escape(data["why"])}</p>'
    return (
        f'<p id="question-{key}" class="try-question">{question}</p>{controls}'
        f'<details id="{detail_id}" class="try-work">'
        f'<summary aria-describedby="question-{key}"><span>{escape(labels["show"])}</span>'
        f'<span>{escape(labels["hide"])}</span></summary>'
        f'<div class="try-explanation">{solution}</div></details>'
    )


def store_action(key, apple_id, name, download, source="HomeCatalog", note=None):
    initial = escape(store_link(apple_id, source))
    alternate = ' data-practised="' + escape(store_link(apple_id, "HomePractice")) + '"' if source == "HomeCatalog" else ""
    message = (f'<small id="market-note" style="display:block;margin:0 20px 12px;line-height:1.5">'
               f'{escape(note)}</small>') if note else ""
    reference = ' aria-describedby="market-note"' if note else ""
    return (
        f'{message}<a href="{initial}" class="try-store" data-store="{key}"{alternate}{reference} '
        f'aria-label="{escape(download)} — {escape(name)}" dir="ltr">'
        '<span lang="en">App Store</span><span aria-hidden="true">↗</span></a>'
    )


def card(app, locale, prefix, copy, website, tag, download):
    key = app["id"]
    labels = CATALOG[locale["code"]]
    sample = labels["cards"][key]
    title = escape(sample["name"])
    subtitle = escape(sample.get("subtitle") or tag)
    icon = prefix + (app.get("image") or f"assets/icons/{key}.jpg")
    subject = escape(website + sample["path"])
    released = app.get("storeId")
    store = store_action(key, released, sample["name"], download, note=sample.get("marketNote")) if released else ""
    visit = escape(copy["visit_label"])
    link_class = "practice-link" if key == "computer-science" else "try-link"
    return (
        f'<article class="try-card" id="try-{key}" data-sample="{key}" data-reveal '
        f'style="--app-color:{app["color"]}" aria-labelledby="name-{key}">'
        f'<a class="app-card" data-app-category="learning" data-app-id="{key}" '
        f'href="{escape(website)}" aria-label="{visit} {title}">'
        f'<img class="app-icon" src="{escape(icon)}" width="56" height="56" alt="" loading="lazy" decoding="async">'
        f'<div class="try-heading"><h3 id="name-{key}"><bdi>{title}</bdi></h3><p>{subtitle}</p></div>'
        '<span class="try-arrow" aria-hidden="true">↗</span></a>'
        '<div class="try-task">'
        f'<a class="{link_class}" data-practice-url="{key}" href="{subject}">'
        f'<span>{escape(sample["topic"])}</span><span aria-hidden="true">↗</span></a>'
        f'{exercise(key, labels, sample)}</div>{store}</article>'
    )


def study_example(code, download):
    labels = CATALOG[code]
    sample = labels["study"]
    return (
        '<section id="practice" class="ap-wrap study-sample" aria-labelledby="study-title">'
        '<div class="try-card" data-sample="study">'
        f'<h2 id="study-title">{escape(sample["topic"])}</h2>'
        f'{exercise("study", labels, sample)}'
        f'{store_action("anypractice", STUDY, "Have2Know", download, "StudyTour", labels["cards"]["anypractice"].get("marketNote"))}'
        '</div></section>'
    )


def collection_schema(locale, listed):
    entries = []
    for app in listed:
        if app["category"] != "learning":
            continue
        key = app["id"]
        sample = CATALOG[locale["code"]]["cards"][key]
        route = (HOME if key in ("anypractice", "computer-science", "economics")
                 else "https://ultim8digital.github.io/") + key + "/" + locale["path"]
        if key == "anypractice":
            route += "index.html"
        entries.append({"@type": "ListItem", "position": len(entries) + 1,
                        "name": sample["name"], "url": route + sample["path"]})
    return {"@context": "https://schema.org", "@type": "ItemList",
            "@id": HOME + locale["path"] + "#learn",
            "name": CATALOG[locale["code"]]["intro"],
            "numberOfItems": len(entries), "itemListElement": entries}

