#!/usr/bin/env python3
"""Check generated locale coverage, navigation, assets and search metadata."""

import json
import re
import unicodedata
import xml.etree.ElementTree as ET
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urljoin, urlsplit, unquote, parse_qs
from learning import CATALOG, store_link, STUDY

ROOT = Path(__file__).resolve().parents[1]
BASE = "https://ultim8digital.github.io/home/"
APP_BASE = BASE + "anypractice/"


class Page(HTMLParser):
    def __init__(self):
        super().__init__()
        self.nodes = []
        self.ids = []
        self.text = []

    def handle_starttag(self, tag, attributes):
        attributes = dict(attributes)
        self.nodes.append((tag, attributes))
        if "id" in attributes:
            self.ids.append(attributes["id"])

    def handle_data(self, data):
        self.text.append(data)

    def find(self, tag, **attributes):
        return [a for t, a in self.nodes if t == tag and all(a.get(k) == v for k, v in attributes.items())]


def check_references(page, path, canonical):
    for tag, attributes in page.nodes:
        ref = attributes.get("src") or (attributes.get("href") if tag in ["link", "a", "use"] else None)
        if not ref or ref.startswith(("mailto:", "https:")):
            continue
        url = urlsplit(urljoin(canonical, ref))
        target = ROOT / "docs" / unquote(url.path.removeprefix("/home/"))
        assert target.exists(), (path, ref)
        if target.is_dir():
            target /= "index.html"
        assert target.is_file(), (path, ref)
        if url.fragment and target.resolve() == path.resolve():
            assert unquote(url.fragment) in page.ids, (path, "missing fragment", ref)


def check_anypractice(locales):
    from anypractice import FIELDS, KINDS
    source = ROOT / "src/anypractice"
    web = json.loads((source / "website-copy.json").read_text())
    native = json.loads((source / "native-copy.json").read_text())
    catalog = json.loads((source / "catalog.json").read_text())
    full = json.loads((source / "privacy-full.json").read_text())
    codes = {l["code"] for l in locales}
    assert set(web) == set(native) == set(catalog) == codes
    assert len(list((ROOT / "docs/anypractice").rglob("*.html"))) == 3 * len(locales)
    assert not list((ROOT / "docs/anypractice").rglob("*.json")), "Source data must not be published"
    expected = {}
    for kind in KINDS:
        expected[kind] = {l["hreflang"]: APP_BASE + l["path"] + kind + ".html" for l in locales}
        expected[kind]["x-default"] = APP_BASE + kind + ".html"
    for locale in locales:
        code = locale["code"]
        assert set(web[code]) == FIELDS
        assert all(isinstance(v, str) and v.strip() for v in web[code].values())
        limits = ''.join(str(unicodedata.digit(c)) if c.isdigit() else c for c in web[code]["pro_limits"])
        assert all(re.search(r'(?<!\d)' + n + r'(?!\d)', limits) for n in ["30", "60", "10", "50", "5"]), (code, "personal generation limits")
        assert not re.search(r'(?<!\d)20(?!\d)', limits), (code, "retired shared request cap")
        prices = ''.join(str(unicodedata.digit(c)) if c.isdigit() else c for c in web[code]["pro_price"]).replace(",", ".").replace("٫", ".")
        assert all(n in prices for n in ["9.99", "99.99"]), (code, "approved prices")
        for kind in KINDS:
            path = ROOT / "docs/anypractice" / locale["path"] / (kind + ".html")
            raw = path.read_text()
            page = Page(); page.feed(raw)
            canonical = APP_BASE + locale["path"] + kind + ".html"
            assert "@@" not in raw and "�" not in raw, path
            assert len(page.ids) == len(set(page.ids)), (path, "duplicate IDs")
            assert len(page.find("h1")) == 1, path
            assert page.find("html")[0]["lang"] == code and page.find("html")[0]["dir"] == locale["dir"]
            assert page.find("link", rel="canonical")[0]["href"] == canonical
            assert page.find("meta", **{"property": "og:url"})[0]["content"] == canonical
            assert page.find("meta", **{"property": "og:locale"})[0]["content"] == locale["og_locale"]
            assert page.find("meta", name="description")[0]["content"].strip()
            assert {a["hreflang"]: a["href"] for a in page.find("link", rel="alternate")} == expected[kind]
            menu = [a for a in page.find("a") if "hreflang" in a]
            assert len(menu) == len(locales)
            assert [a["lang"] for a in menu if a.get("aria-current") == "page"] == [code]
            assert {a["lang"]: urljoin(canonical, a["href"]) for a in menu} == {l["code"]: APP_BASE + l["path"] + kind + ".html" for l in locales}
            assert page.find("a", href="mailto:ultim8digital@gmail.com")
            assert page.find("a", href="https://www.apple.com/legal/internet-services/itunes/dev/stdeula/")
            assert page.find("a", **{"class": "ap-studio"})[0]["href"] == ("../../" if locale["path"] else "../") + locale["path"]
            schema = json.loads(re.search(r'<script type="application/ld\+json">(.*?)</script>', raw, re.S)[1])
            assert schema["url"] == canonical and schema["inLanguage"] == code
            assert schema["publisher"]["name"] == "Oleg Korunov"
            assert "offers" not in schema and "aggregateRating" not in schema
            store_links = page.find("a", href="https://apps.apple.com/app/id6836826503")
            assert len(store_links) == (1 if kind == "index" else 0), (code, kind, "Have2Know download link")
            if kind == "index":
                assert schema["@type"] == "SoftwareApplication"
                assert schema["downloadUrl"] == "https://apps.apple.com/app/id" + STUDY
                assert page.find("meta", name="apple-itunes-app", content="app-id=" + STUDY)
                assert page.find("a", href=store_link(STUDY, "StudyTour"))
                assert page.find("section", id="practice") and page.find("details", id="solution-study")
                assert CATALOG[code]["study"]["question"] in ''.join(page.text)
                notice = CATALOG[code]["cards"]["anypractice"].get("marketNote")
                if notice:
                    assert raw.count(notice) == 2 and web[code]["launch"] not in raw
                    assert page.find("a", **{"aria-describedby": "market-note", "data-store": "anypractice"})
                assert schema["operatingSystem"] == "iOS 26, iPadOS 26"
                screen_images = [a for a in page.find("img") if "data-screen-language" in a]
                assert len(screen_images) == 5
                assert {a["data-screen-language"] for a in screen_images} == {"ru" if code == "ru" else "en"}
            if kind in ["index", "support"]:
                assert web[code]["pro_label"] in ''.join(page.text), (code, kind, "Pro recommendation")
                assert web[code]["pro_value"] in ''.join(page.text), (code, kind, "Pro benefit")
                assert web[code]["connections"] in ''.join(page.text), (code, kind, "provider access")
            if kind == "support":
                assert web[code]["support_create"] in ''.join(page.text), (code, "generation and saved study")
            if kind == "privacy":
                if code in full:
                    original = Page(); original.feed(full[code])
                    text = ''.join(page.text)
                    assert all(t in text for t in original.text), (code, "preserve published privacy facts")
                else:
                    assert all(s["text"] in ''.join(page.text) for s in native[code]["privacy"]), (code, "native privacy facts")
                    assert web[code]["privacy_extra"] in ''.join(page.text)
                    assert web[code]["privacy_site"] in ''.join(page.text)
            check_references(page, path, canonical)
    return expected


def check_headings(path):
    """Check separately displayed title lines, including the three Home slogans."""
    source = path.read_text(encoding="utf-8")
    blocks = re.findall(r"<h[1-6]\b[^>]*>(.*?)</h[1-6]>", source, re.S)
    blocks += re.findall(r'<div class="container strip-inner">(.*?)</div>', source, re.S)
    for block in blocks:
        for line in re.split(r"<br\s*/?>|</?span\b[^>]*>", block):
            visible = re.sub(r"<[^>]*>", "", line).rstrip()
            assert not re.search(r"(?<!\.)[.。．।۔｡]$", visible), (path, visible)


def check():
    locales = json.loads((ROOT / "src/locales.json").read_text())
    apps = json.loads((ROOT / "src/apps.json").read_text())
    hidden = {app["id"] for app in apps if not app.get("listed", True)}
    apps = [app for app in apps if app.get("listed", True)]
    app_ids = {a["id"] for a in apps}
    regions = json.loads((ROOT / "src/atlas-routes.json").read_text())
    atlas_base = BASE + "atlas-of-oblivion/"
    assert len(set(regions.values())) == len(regions) == len(locales)
    expected = {l["hreflang"]: BASE + l["path"] for l in locales}
    expected["x-default"] = BASE
    for locale in locales:
        path = ROOT / "docs" / locale["path"] / "index.html"
        raw = path.read_text()
        assert "@@" not in raw, path
        page = Page()
        page.feed(raw)
        assert len(page.ids) == len(set(page.ids)), (locale["code"], "duplicate IDs")
        root = page.find("html")[0]
        assert root["lang"] == locale["code"] and root["dir"] == locale["dir"]
        assert page.find("link", rel="canonical")[0]["href"] == BASE + locale["path"]
        assert {a["hreflang"]: a["href"] for a in page.find("link", rel="alternate")} == expected
        menu = [a for a in page.find("a") if "hreflang" in a]
        assert len(menu) == len(locales)
        assert [a["lang"] for a in menu if a.get("aria-current") == "page"] == [locale["code"]]
        assert {a["lang"]: urljoin(BASE + locale["path"], a["href"]) for a in menu} == {l["code"]: BASE + l["path"] for l in locales}
        cards = [a for a in page.find("a") if a.get("class") == "app-card"]
        assert {a["href"] for a in cards} == {
            atlas_base + regions[locale["code"]] + "/" if app["id"] == "atlas-of-oblivion" else
            app.get("website", f'https://ultim8digital.github.io/{app["id"]}/') + locale["path"]
            + ("index.html" if app["id"] == "anypractice" else "") for app in apps
        }
        assert [a["data-app-id"] for a in cards] == [app["id"] for app in apps]
        assert len(cards) == len(app_ids)
        assert f'<span class="small-count">{len(apps)}</span>' in raw
        assert page.find("a", **{"data-app-id": "anypractice"})[0]["href"] == APP_BASE + locale["path"] + "index.html"
        # Every icon around the studio mark must be reachable without JavaScript.
        studio, = page.find("a", **{"class": "studio-tile"})
        assert studio["href"] == "#apps" and studio["aria-labelledby"] in page.ids
        circle = [a for a in page.find("a") if "orbit-icon" in a.get("class", "").split()]
        assert len(circle) == 13 and all(a.get("aria-label", "").strip() for a in circle)
        assert not [i for i in page.find("img") if "orbit-icon" in i.get("class", "").split()]
        for position, key in {1: "unlocky", 5: "im-bored", 7: "heartwood", 10: "atlas-of-oblivion", 11: "runbase"}.items():
            link, = page.find("a", **{"class": f"orbit-icon orbit-{position}"})
            card, = page.find("a", **{"data-app-id": key})
            assert link["href"] == card["href"] and link["aria-label"] == card["aria-label"]
        catalog = CATALOG[locale["code"]]["cards"]
        samples = {key: sample for key, sample in catalog.items() if key not in hidden}
        for key in hidden:
            assert f"try-{key}" not in page.ids and f"#try-{key}" not in raw
            assert not page.find("article", **{"data-sample": key})
            assert BASE + key + "/" not in raw
        practice_icons = {
            2: "periodic-table", 3: "geography", 4: "biology", 6: "geometry",
            8: "anypractice", 12: "algebra", 13: "physics",
        }
        for position, key in practice_icons.items():
            link, = page.find("a", **{"class": f"orbit-icon orbit-{position}"})
            assert link["href"] == f"#try-{key}" and link["href"][1:] in page.ids
            assert link["aria-label"] == samples[key]["name"] + " — " + samples[key]["topic"]
            tag, image = page.nodes[page.nodes.index(("a", link)) + 1]
            assert tag == "img" and image["src"] == ("../" if locale["path"] else "") + f"assets/icons/{key}.jpg"
        assert page.find("a", href="#learn")
        assert list(samples) == [a["id"] for a in apps if a["category"] == "learning"]
        links = [a for a in page.find("a") if urlsplit(a.get("href","")).netloc == "apps.apple.com"]
        released = {a["id"]: a["storeId"] for a in apps if a.get("storeId")}
        assert set(practice_icons.values()) == set(released), (path, "missing or extra practice icon")
        assert len(links) == len(released) == 7
        assert len(set(released.values())) == len(released)
        assert set(samples) - set(released) == {"economics", "computer-science"} - hidden
        assert "�" not in raw
        for key, sample in samples.items():
            assert page.find("article", id="try-" + key)
            target, = page.find("a", **{"data-practice-url": key})
            info, = page.find("a", **{"data-app-id": key})
            assert target["href"] == info["href"] + sample["path"]
            assert sample["question"] in ''.join(page.text)
            assert page.find("details", id="solution-" + key)
            if key == "economics":
                assert page.find("input", id="pies", type="range", min="0", max="6")
            else:
                assert sample["answer"] and all(sample["choices"])
            if key in released:
                store, = page.find("a", **{"data-store":key})
                assert store["href"] == store_link(released[key], "HomeCatalog")
                assert store["data-practised"] == store_link(released[key], "HomePractice")
                assert sample["name"] in store["aria-label"]
                expected_note = key == "anypractice" and locale["code"] in ("zh-Hans", "zh-Hant")
                assert bool(sample.get("marketNote")) == expected_note
                if expected_note:
                    assert store["aria-describedby"] == "market-note" and raw.count(sample["marketNote"]) == 1
                assert parse_qs(urlsplit(store["href"]).query)["pt"] == ["129444097"]
            else:
                assert not page.find("a", **{"data-store":key})
        org, group = json.loads(re.search(r'<script type="application/ld\+json">(.*?)</script>',raw,re.S)[1])
        assert org["@type"] == "Organization" and group["@type"] == "ItemList"
        assert group["numberOfItems"] == len(samples)
        assert [item["url"] for item in group["itemListElement"]] == [a["href"] for a in page.find("a") if "data-practice-url" in a]
        assert [item["name"] for item in group["itemListElement"]] == [sample["name"] for sample in samples.values()]
        if "computer-science" in app_ids:
            practice_url = BASE + "computer-science/" + locale["path"] + "#practice"
            orbit_link, = page.find("a", **{"class": "orbit-icon orbit-9"})
            exercise_link, = page.find("a", **{"class": "practice-link"})
            assert orbit_link["href"] == practice_url and orbit_link["aria-label"]
            assert exercise_link["href"] == practice_url + "-next-bits"
            bits = samples["computer-science"]
            assert bits["choices"] == ["8", "12", "14"] and bits["correct"] == 1
        chapters = [a for a in page.find("article") if a.get("class") == "story-chapter"]
        assert len(chapters) == 3
        image_key = json.loads((ROOT / "src/chemistry-previews.json").read_text())[locale["code"]]
        assert len(page.find("img", src=("../" if locale["path"] else "") + image_key)) == 2
        assert page.find("a", href="#try-periodic-table", **{"class": "chapter-link try-chapter"})
        assert len(page.find("button")) == 1, "Catalog must have no filtering controls"
        # Keep the contact link in the footer only.
        mailbox = "ultim8digital@gmail.com"
        mail = "mailto:" + mailbox
        assert org["email"] == mailbox and len(page.find("a", href=mail)) == 1
        nav = raw.split('<nav class="main-nav"', 1)[1].split('</nav>', 1)[0]
        assert re.findall(r'<a href="([^"]+)"', nav) == ["#apps", "#studio"], path
        address, = page.find("a", **{"class": "footer-brand"})
        assert address["href"] == mail and address["dir"] == "ltr" and address["id"] == "contact"
        assert '>' + mailbox.upper() + '</a>' in raw
        assert "contact-section" not in raw and "github.com/" not in raw and "github-link" not in raw
        footer = raw.split('<footer class="site-footer">')[1].split("</footer>")[0]
        assert "© 2026 ULTIMATE DIGITAL</bdi>" in footer
        assert not re.search(r"[.。．।۔｡]\s*</(?:bdi|p)>", footer), path
        assert page.find("meta", **{"property": "og:locale"})[0]["content"] == locale["og_locale"]
        check_references(page, path, BASE + locale["path"])
        if locale.get("copy", locale["code"]) != "en":
            for english in ["Skip to content", "Find your next app", "Pause animations", "Back to top"]:
                assert english not in raw, (locale["code"], "untranslated", english)
    for path in (ROOT / "docs").rglob("index.html"):
        check_headings(path)
    app_expected = check_anypractice(locales)
    cs_base = BASE + "computer-science/"
    cs_store = json.loads((ROOT / "src/computer-science-store.json").read_text())
    assert cs_store["state"] in {"prelaunch", "public"}
    computer_science = {}
    for suffix in ("", "support/", "privacy/"):
        translations = {l["hreflang"]: cs_base + l["path"] + suffix for l in locales}
        translations["x-default"] = cs_base + suffix
        for locale in locales:
            url = translations[locale["hreflang"]]
            path = ROOT / "docs/computer-science" / locale["path"] / suffix / "index.html"
            page = Page()
            page.feed(path.read_text())
            assert page.find("link", rel="canonical")[0]["href"] == url, path
            assert {a["hreflang"]: a["href"] for a in page.find("link", rel="alternate")} == translations, path
            store_links = [a for a in page.find("a") if urlsplit(a.get("href", "")).hostname == "apps.apple.com"]
            if suffix == "":
                assert page.find("body")[0].get("data-store-state") == cs_store["state"], path
                assert page.find("meta", name="apple-itunes-app", content="app-id=6841535204"), path
                for anchor in ["practice", "practice-next-bits", "practice-curriculum-hex-color", "practice-curriculum-grid-boundary"]:
                    assert page.ids.count(anchor) == 1, (path, anchor)
                assert len(page.find("details", **{"class": "practice-solution"})) == 3, path
                assert sum("data-explanation" in attrs for attrs in page.find("ol")) == 3, path
                hint_indices = [attrs["data-hint"] for attrs in page.find("template") if "data-hint" in attrs]
                assert hint_indices == ["0", "2", "0", "1", "1", "2"], (path, hint_indices)
                bits = CATALOG[locale["code"]]["cards"]["computer-science"]
                assert page.find("article", id="practice-next-bits", **{"data-correct-index": str(bits["correct"])})
                assert bits["topic"] in page.text and bits["question"] in page.text, path
                assert page.find("div", **{"data-bits": "10", "dir": "ltr"})
                assert "1100₂ = 8 + 4 = 12" in page.text, path
            if suffix == "" and cs_store["state"] == "public":
                assert len(store_links) == 4 and all(a["href"] == cs_store["appStoreURL"] and
                                                     "data-cs-store-link" in a for a in store_links), path
            else:
                assert not store_links, path
            check_references(page, path, url)
            computer_science[url] = translations
    child_sitemap = ET.parse(ROOT / "docs/computer-science/sitemap.xml")
    assert {el.text for el in child_sitemap.iter("{http://www.sitemaps.org/schemas/sitemap/0.9}loc")} == set(computer_science)
    sitemap = ET.parse(ROOT / "docs/sitemap.xml").getroot()
    economics = {}
    eco_base = BASE + "economics/"
    for part in ["", "lessons/opportunity-cost/", "privacy/", "support/"]:
        variants = {}
        group_urls = []
        for locale in locales:
            p = ROOT / "docs/economics" / locale["path"] / part / "index.html"
            doc = Page()
            doc.feed(p.read_text())
            url = eco_base + locale["path"] + part
            group_urls.append(url)
            assert doc.find("link", rel="canonical", href=url)
            assert not any(urlsplit(a["href"]).hostname == "apps.apple.com" for a in doc.find("a"))
            variants[doc.find("html")[0]["lang"]] = url
            if not part:
                assert doc.find("p", **{"class":"availability"})
                assert doc.find("a", href=url+"lessons/opportunity-cost/")
                assert CATALOG[locale["code"]]["cards"]["economics"]["topic"] in doc.find("meta", name="description")[0]["content"]
            if part.startswith("lessons"):
                assert doc.find("input", id="pies", min="0", max="6")
            check_references(doc, p, url)
        variants["x-default"] = eco_base + part
        assert len(variants) == len(locales) + 1
        for url in group_urls:
            economics[url] = variants
    assert set(economics) == {el.text for el in ET.parse(ROOT / "docs/economics/sitemap.xml").iter("{http://www.sitemaps.org/schemas/sitemap/0.9}loc")}
    atlas = {}
    route = ROOT / "docs/atlas-of-oblivion"
    for suffix in ("", "support/", "privacy/"):
        group = {code: atlas_base + code + "/" + suffix for code in regions.values()}
        group["x-default"] = atlas_base + suffix
        for code in regions.values():
            page = Page()
            path = route / code / suffix / "index.html"
            page.feed(path.read_text())
            assert page.find("link", rel="canonical")[0]["href"] == group[code], path
            alternates = {a["hreflang"]: a["href"] for a in page.find("link", rel="alternate") if "hreflang" in a}
            assert alternates == group, path
            atlas[group[code]] = group
    assert set(atlas) == {el.text for el in ET.parse(route / "sitemap.xml").iter("{http://www.sitemaps.org/schemas/sitemap/0.9}loc")}
    invitation = Page()
    invitation.feed((route / "join/index.html").read_text())
    assert "noindex" in invitation.find("meta", name="robots")[0]["content"]
    assert len(sitemap) == len(locales) * 14
    locations = [e.find("{http://www.sitemaps.org/schemas/sitemap/0.9}loc").text for e in sitemap]
    assert len(locations) == len(set(locations))
    assert set(locations) == set(expected.values()) | set(computer_science) | set(economics) | set(atlas) | {v for group in app_expected.values() for v in group.values()}
    for entry in sitemap:
        location = entry.find("{http://www.sitemaps.org/schemas/sitemap/0.9}loc").text
        alternate_expected = app_expected[location.rsplit("/", 1)[-1].removesuffix(".html")] if location.startswith(APP_BASE) else computer_science.get(location, expected)
        if location in atlas:
            alternate_expected = atlas[location]
        if location in economics:
            alternate_expected = economics[location]
        links = entry.findall("{http://www.w3.org/1999/xhtml}link")
        assert {l.attrib["hreflang"]: l.attrib["href"] for l in links} == alternate_expected
    print(f'PASS: {len(locales)} Home locales, {len(locales) * len(app_ids)} app links, {len(locales) * 3} Have2Know pages, {len(computer_science)} Computer Science pages, {len(economics)} Economics pages, practice, store routes, privacy, assets, RTL, languages and {len(sitemap)} sitemap entries')


if __name__ == "__main__":
    check()
