#!/usr/bin/env python3
"""Build every localized GitHub Pages entry point using Python's stdlib."""

import html
import hashlib
import json
import re
import shutil
from pathlib import Path
from localization import load_copy
from anypractice import build_anypractice
import learning
from computer_science import build_computer_science

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "src"
OUTPUT = ROOT / "docs"
BASE_URL = "https://ultim8digital.github.io/home/"


def escape(value):
    return html.escape(str(value), quote=True)


ATLAS_CODES = json.loads((SOURCE / "atlas-routes.json").read_text(encoding="utf-8"))


def make_cards(apps, locale, prefix, copy, localized, tags, practice):
    cards = []
    orbit_slots = {"unlocky": 1, "im-bored": 5, "heartwood": 7, "atlas-of-oblivion": 10, "runbase": 11}
    orbit_links = {}
    language = locale["code"]
    samples = learning.CATALOG[language]
    download = json.loads((SOURCE / "anypractice/downloads.json").read_text())[language]["label"]
    introduced = False
    for app in apps:
        website = app.get("website", "https://ultim8digital.github.io/{}/".format(app["id"])) + locale["path"]
        if app["id"] == "atlas-of-oblivion":
            website = app["website"] + ATLAS_CODES[language] + "/"
        if app["category"] == "learning":
            if not introduced:
                cards.append('<div class="learn-intro" id="learn">'
                             f'<p class="eyebrow">{escape(tags["anypractice"])}</p>'
                             f'<h2>{escape(samples["intro"])}</h2></div>')
                introduced = True
            if app["id"] == "anypractice":
                website += "index.html"
            cards.append(learning.card(app, locale, prefix, copy, website, tags[app["id"]], download))
            if app["id"] == "computer-science":
                label = escape(samples["cards"][app["id"]]["name"] + " — " + practice["practice"])
                orbit_links["orbit_9"] = (
                    f'<a class="orbit-icon orbit-9" href="{escape(website)}#practice" aria-label="{label}">'
                    f'<img src="{prefix}assets/icons/computer-science.jpg" width="100" height="100" alt=""></a>'
                )
            continue
        content = ({key: app[key][language] for key in ["name", "description"]}
                   if language in ["en", "ru"] else localized[language][app["id"]])
        name = escape(content["name"])
        if app["id"] in orbit_slots:
            slot = orbit_slots[app["id"]]
            icon = escape(app.get("icon", app["id"]))
            priority = ' fetchpriority="high"' if slot == 1 else ""
            orbit_links[f"orbit_{slot}"] = (
                f'<a class="orbit-icon orbit-{slot}" href="{escape(website)}" '
                f'aria-label="{escape(copy["visit_label"])} {name}">'
                f'<img src="{prefix}assets/icons/{icon}.jpg" width="100" height="100" alt=""{priority}></a>'
            )
        card = (
            '<a class="app-card" data-reveal data-app-category="{category}" data-app-id="{id}" '
            'style="--app-color:{color}" href="{url}" '
            'aria-label="{label} {name}">'
            '<div class="app-card-top">'
            '<img class="app-icon" src="{prefix}assets/icons/{icon}.jpg" '
            'width="76" height="76" alt="" loading="lazy" decoding="async">'
            '<span class="app-tag">{tag}</span></div>'
            '<h3><bdi>{name}</bdi></h3><p class="app-description">{description}</p>'
            '<span class="app-card-bottom"><span>{visit}</span>'
            '<span class="app-card-arrow" aria-hidden="true">↗</span></span></a>'.format(
                category=escape(app["category"]),
                color=escape(app["color"]),
                url=escape(website),
                label=escape(copy["visit_label"]),
                name=name,
                prefix=prefix,
                id=escape(app["id"]),
                icon=escape(app.get("icon", app["id"])),
                tag=escape(tags[app["id"]]),
                description=escape(content["description"]),
                visit=escape(copy["visit"]),
            )
        )
        cards.append(card)
    return "\n".join(cards), orbit_links


def make_story(locale, prefix, copy):
    chapters, scenes = [], []
    language = locale["code"]
    # Chemistry uses the original image published in each language's gallery.
    previews = json.loads((SOURCE / "chemistry-previews.json").read_text(encoding="utf-8"))
    preview_language = "ru" if language == "ru" else "en"
    for index, (topic, app) in enumerate([
        ("learn", "periodic-table"),
        ("move", "unlocky"),
        ("play", "im-bored"),
    ]):
        exercise = ""
        if topic == "learn":
            path = SOURCE / previews[language]
            if not path.is_file() or hashlib.sha256(path.read_bytes()).hexdigest()[:16] != path.stem:
                raise ValueError("Chemistry preview not found or changed: " + language)
            image = escape(prefix + previews[language])
            label = escape(learning.CATALOG[language]["intro"])
            exercise = f' <a class="chapter-link try-chapter" href="#try-periodic-table">{label} <span aria-hidden="true">↓</span></a>'
        else:
            images = list((SOURCE / "assets" / "story").glob(topic + "-" + preview_language + ".*"))
            if len(images) != 1:
                raise ValueError("Expected one product preview for " + topic + " / " + language)
            image = escape(prefix + "assets/story/" + images[0].name)
        url = "https://ultim8digital.github.io/{}/{}".format(app, locale["path"])
        field = lambda suffix: escape(copy["story_" + topic + "_" + suffix]).replace("\n", "<br>")
        device = '<div class="story-device"><img src="{}" width="600" height="1300" alt="{}" loading="lazy" decoding="async"></div>'
        chapters.append(
            '<article class="story-chapter" data-chapter="{index}" data-reveal>'
            '<div class="chapter-copy"><p class="chapter-label">{label}</p>'
            '<h3>{title}</h3><p class="chapter-description">{description}</p>'
            '<a class="chapter-link" href="{url}">{link} <span aria-hidden="true">↗</span></a>{exercise}</div>'
            '<figure class="chapter-preview">{device}</figure></article>'.format(
                index=index, label=field("label"), title=field("title"),
                description=field("description"), url=escape(url), link=field("link"),
                device=device.format(image, field("alt")), exercise=exercise,
            )
        )
        scenes.append(
            '<div class="story-scene{active}" data-scene="{index}">'
            '{device}'
            '<img class="scene-badge" src="{prefix}assets/icons/{app}.jpg" width="76" height="76" alt="" loading="lazy">'
            '</div>'.format(
                active=" is-active" if index == 0 else "", index=index,
                device=device.format(image, ""), prefix=prefix, app=app,
            )
        )
    return "\n".join(chapters), "\n".join(scenes)


def make_languages(locales, locale, prefix, copy):
    links = []
    for other in locales:
        links.append('<a href="{url}" lang="{lang}" hreflang="{hreflang}" dir="auto"{current}>{name}</a>'.format(
            url=escape(prefix + other["path"] or "./"), lang=other["code"],
            hreflang=other["hreflang"], name=escape(other["name"]),
            current=' aria-current="page"' if other["code"] == locale["code"] else ""))
    return ('<details class="language-picker"><summary aria-label="{label}: {name}">'
            '<span aria-hidden="true">◎</span><bdi class="language-current" lang="{code}">{name}</bdi>'
            '<span class="language-short" aria-hidden="true">{short}</span>'
            '<span class="language-chevron" aria-hidden="true">⌄</span></summary>'
            '<nav class="languages" aria-label="{label}">{links}</nav></details>').format(
                label=escape(copy["language_label"]), name=escape(locale["name"]),
                code=locale["code"], short=escape(locale["code"].upper()), links="".join(links))


def make_alternates(locales, xml=False, base=BASE_URL, suffix=""):
    tag = "xhtml:link" if xml else "link"
    entries = [(l["hreflang"], base + l["path"] + suffix) for l in locales] + [("x-default", base + suffix)]
    return "\n".join('<{tag} rel="alternate" hreflang="{lang}" href="{url}"{end}>'.format(
        tag=tag, lang=lang, url=escape(url), end="/" if xml else "") for lang, url in entries)


def build():
    apps = json.loads((SOURCE / "apps.json").read_text(encoding="utf-8"))
    locales = json.loads((SOURCE / "locales.json").read_text(encoding="utf-8"))
    localized = json.loads((SOURCE / "app-localizations.json").read_text(encoding="utf-8"))
    practice_copy = json.loads((SOURCE / "computer-science-practice.json").read_text(encoding="utf-8"))
    template = (SOURCE / "index.template.html").read_text(encoding="utf-8")
    ids = [app["id"] for app in apps]
    if len(ids) != len(set(ids)):
        raise ValueError("App IDs must be unique")
    for app in apps:
        if not re.fullmatch(r"[a-z0-9-]+", app["id"]):
            raise ValueError("Use the published app website's repository slug as its ID")
        if not re.fullmatch(r"#[a-fA-F0-9]{6}", app["color"]):
            raise ValueError("App colors must be hexadecimal colors")
        icon = app.get("icon", app["id"])
        if app.get("image") == "economics/icon.png" and app["id"] == "economics":
            if not (SOURCE / app["image"]).is_file():
                raise ValueError("Economics icon is missing")
        elif not re.fullmatch(r"[a-z0-9-]+", icon) or not (SOURCE / "assets" / "icons" / (icon + ".jpg")).is_file():
            raise ValueError("Missing icon for " + app["id"])

    for key in ["code", "path", "hreflang"]:
        if len({locale[key] for locale in locales}) != len(locales):
            raise ValueError("Duplicate locale " + key)
    if set(localized) != {locale["code"] for locale in locales}:
        raise ValueError("App translations must cover exactly the supported locales")
    for locale in locales:
        code, path = locale["code"], locale["path"]
        if path != ("" if code == "en" else code + "/") or not re.fullmatch(r"[a-z]{2}(?:-[A-Za-z0-9]+)?", code):
            raise ValueError("Invalid locale route: " + code)
        if locale["dir"] not in ["ltr", "rtl"]:
            raise ValueError("Invalid text direction: " + code)
        if set(localized[code]) != set(ids):
            raise ValueError("Incomplete app catalog: " + code)
        for content in localized[code].values():
            if set(content) != {"name", "description"} or not all(isinstance(v, str) and v.strip() for v in content.values()):
                raise ValueError("Incomplete app translation: " + code)

    # Keep translations and their positional category tags intact for unlisted apps.
    listed = [app for app in apps if app.get("listed", True)]
    icon_dir = SOURCE / "assets" / "icons"
    published_icons = {app.get("icon", app["id"]) + ".jpg" for app in listed}
    unlisted_icons = {name + ".jpg" for app in apps if not app.get("listed", True)
                      for name in (app["id"], app.get("icon", app["id"]))} - published_icons

    def ignore_unlisted(directory, names):
        return unlisted_icons.intersection(names) if Path(directory) == icon_dir else set()

    OUTPUT.mkdir(exist_ok=True)
    shutil.copytree(SOURCE / "assets", OUTPUT / "assets", dirs_exist_ok=True, ignore=ignore_unlisted)
    for name in unlisted_icons:
        (OUTPUT / "assets" / "icons" / name).unlink(missing_ok=True)
    for locale in locales:
        language = locale["code"]
        copy, tags = load_copy(SOURCE, locale, apps)
        prefix = "../" if locale["path"] else ""
        canonical = BASE_URL + locale["path"]
        values = {key: escape(value.replace("Ultimate Digital", "ULTIMATE DIGITAL")).replace("\n", "<br>") for key, value in copy.items()}
        structured_data = {
            "@context": "https://schema.org",
            "@type": "Organization",
            "name": "ULTIMATE DIGITAL",
            "url": BASE_URL,
            "logo": BASE_URL + "assets/favicon.svg",
            "email": "ultim8digital@gmail.com",
            "sameAs": ["https://github.com/ultim8digital"],
        }
        samples = learning.CATALOG[language]
        structured_data = [structured_data, learning.collection_schema(locale)]
        chapters, scenes = make_story(locale, prefix, copy)
        cards, orbit_links = make_cards(listed, locale, prefix, copy, localized, tags, practice_copy[language])
        values.update({
            "lang": language,
            "direction": locale["dir"],
            "locale_script": locale["script"],
            "canonical": escape(canonical),
            "asset_prefix": prefix,
            "home_path": "./",
            "language_picker": make_languages(locales, locale, prefix, copy),
            "alternate_links": make_alternates(locales),
            "og_locale": locale["og_locale"],
            "app_count": str(len(listed)),
            "app_cards": cards,
            "exercise_label": escape(samples["intro"]),
            "learning_css_version": hashlib.sha256((SOURCE / "assets/learning.css").read_bytes()).hexdigest()[:10],
            "learning_js_version": hashlib.sha256((SOURCE / "assets/learning.js").read_bytes()).hexdigest()[:10],
            **{"sample_" + key.replace("-", "_"): escape(info["name"] + " — " + info["topic"])
               for key, info in samples["cards"].items()},
            **orbit_links,
            "story_chapters": chapters,
            "story_scenes": scenes,
            "motion_css_version": hashlib.sha256((SOURCE / "assets/motion.css").read_bytes()).hexdigest()[:10],
            "motion_js_version": hashlib.sha256((SOURCE / "assets/motion.js").read_bytes()).hexdigest()[:10],
            "site_css_version": hashlib.sha256((SOURCE / "assets/site.css").read_bytes()).hexdigest()[:10],
            "locale_css_version": hashlib.sha256((SOURCE / "assets/locales.css").read_bytes()).hexdigest()[:10],
            "locale_js_version": hashlib.sha256((SOURCE / "assets/locales.js").read_bytes()).hexdigest()[:10],
            "social_image_version": hashlib.sha256((SOURCE / "assets/social-card.png").read_bytes()).hexdigest()[:10],
            "structured_data": json.dumps(structured_data, ensure_ascii=False).replace("</", "<\\/"),
        })

        def substitute(match):
            return values[match.group(1)]

        rendered = re.sub(r"@@([a-z_0-9]+)@@", substitute, template)
        if "@@" in rendered:
            raise ValueError("Unresolved template token")
        destination = OUTPUT / locale["path"] / "index.html"
        destination.parent.mkdir(exist_ok=True)
        destination.write_text(rendered, encoding="utf-8")
        print("Built " + str(destination.relative_to(ROOT)))

    (OUTPUT / ".nojekyll").write_text("", encoding="utf-8")
    anypractice_entries = build_anypractice(SOURCE, OUTPUT, locales)
    sitemap = '<?xml version="1.0" encoding="UTF-8"?>\n'
    sitemap += '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" '
    sitemap += 'xmlns:xhtml="http://www.w3.org/1999/xhtml">\n'
    for locale in locales:
        sitemap += '  <url><loc>' + BASE_URL + locale["path"] + '</loc>'
        sitemap += make_alternates(locales, xml=True) + '</url>\n'
    sitemap += anypractice_entries
    build_computer_science(SOURCE, OUTPUT, locales)
    shutil.copytree(SOURCE / "economics", OUTPUT / "economics", dirs_exist_ok=True)
    section = BASE_URL + "computer-science/"
    for suffix in ["", "support/", "privacy/"]:
        alternates = make_alternates(locales, xml=True, base=section, suffix=suffix)
        for locale in locales:
            url = section + locale["path"] + suffix
            sitemap += "  <url><loc>" + url + "</loc>" + alternates + "</url>\n"
    # Economics uses full regional language codes in its existing HTML.
    section = BASE_URL + "economics/"
    editions = []
    for locale in locales:
        page = (SOURCE / "economics" / locale["path"] / "index.html").read_text(encoding="utf-8")
        code = re.search(r'<html lang="([A-Za-z-]+)"', page)[1]
        editions.append(dict(locale, hreflang=code))
    for suffix in ["", "lessons/opportunity-cost/", "support/", "privacy/"]:
        alternates = make_alternates(editions, xml=True, base=section, suffix=suffix)
        for locale in locales:
            url = section + locale["path"] + suffix
            sitemap += "  <url><loc>" + url + "</loc>" + alternates + "</url>\n"
    section = BASE_URL + "atlas-of-oblivion/"
    atlas = SOURCE / "atlas-of-oblivion"
    if set(ATLAS_CODES) != {l["code"] for l in locales} or len(set(ATLAS_CODES.values())) != len(locales):
        raise ValueError("Missing Atlas localization")
    editions = [{"path": code + "/", "hreflang": code} for code in ATLAS_CODES.values()]
    for suffix in ["", "support/", "privacy/"]:
        alternates = make_alternates(editions, xml=True, base=section, suffix=suffix)
        for locale in editions:
            url = section + locale["path"] + suffix
            if not (atlas / locale["path"] / suffix / "index.html").is_file():
                raise ValueError("Missing " + url)
            sitemap += "  <url><loc>" + url + "</loc>" + alternates + "</url>\n"
    shutil.copytree(atlas, OUTPUT / "atlas-of-oblivion", dirs_exist_ok=True)
    sitemap += '</urlset>\n'
    (OUTPUT / "sitemap.xml").write_text(sitemap, encoding="utf-8")

    not_found = '''<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="robots" content="noindex"><title>Page not found — ULTIMATE DIGITAL</title>
<link rel="icon" href="/home/assets/favicon.svg"><link rel="stylesheet" href="/home/assets/site.css"></head>
<body><main class="container" style="padding-block:100px;max-width:760px">
<p class="eyebrow">ULTIMATE DIGITAL / 404</p><h1 style="font-size:clamp(48px,8vw,80px)">A little off track</h1>
<p class="hero-description">This page has moved or doesn't exist. Your next discovery is back at the studio.</p>
<p class="hero-description" lang="ru">Страница не найдена. Вернитесь на главную — там есть что посмотреть.</p>
<div class="hero-actions"><a class="button button-primary" href="/home/">Back to home ↗</a>
<a class="text-link" href="/home/ru/" lang="ru">На главную →</a></div></main></body></html>'''
    (OUTPUT / "404.html").write_text(not_found, encoding="utf-8")
    print("Ready: {} apps, {} locales".format(len(listed), len(locales)))


if __name__ == "__main__":
    build()
