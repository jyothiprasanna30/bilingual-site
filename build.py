"""Builds the Nadipaar website from the files in content/. Run:  python build.py"""
import argparse, csv, datetime as dt, html, re, shutil, sys
from pathlib import Path

LANGS = ("en", "hi")
COLUMNS = {
    "jetties": ["id", "name_en", "name_hi", "has_ramp", "ticket_window"],
    "routes": ["code", "stop_order", "jetty_id"],
    "fares": ["from", "to", "adult_inr", "child_inr"],
    "notices": ["id", "from", "until", "level", "text_en", "text_hi"],
    "strings": ["key", "en", "hi"],
}
NEEDED = ["nav.home", "nav.fares", "nav.jetties", "home.title", "home.lead", "fares.from", "fares.to",
          "fares.adult", "fares.child", "jetty.name", "jetty.ramp", "jetty.window", "yes", "no",
          "nav.notices", "notice.until", "notice.none", "updated", "skip", "lang.other", "footer.text"]
MONTHS = {
    "en": "January February March April May June July August September October November December".split(),
    "hi": "जनवरी फ़रवरी मार्च अप्रैल मई जून जुलाई अगस्त सितंबर अक्टूबर नवंबर दिसंबर".split(),
}

def read(folder, name, errors):
    """Rows of one CSV file, each with its row number as a spreadsheet shows it."""
    file = f"{name}.csv"
    try:
        with open(folder / file, encoding="utf-8-sig", newline="") as f:
            table = list(csv.reader(f))
    except FileNotFoundError:
        errors.append(f"{file}: the file is missing. Put it back in the content folder.")
        return []
    except UnicodeDecodeError:
        errors.append(f"{file}: the Hindi letters cannot be read. Save the file as 'CSV UTF-8'.")
        return []
    header = [c.strip() for c in table[0]] if table else []
    if header != COLUMNS[name]:
        errors.append(f"{file}, row 1: the headings must be exactly: {', '.join(COLUMNS[name])}.")
        return []
    rows = []
    for number, cells in enumerate(table[1:], start=2):
        cells = [c.strip() for c in cells]
        if not any(cells):
            continue
        if len(cells) != len(header):
            errors.append(f"{file}, row {number}: there are {len(cells)} boxes but {len(header)} headings. Check for an extra comma.")
            continue
        rows.append((number, dict(zip(header, cells))))
    return rows

def date_of(text):
    try:
        return dt.date.fromisoformat(text) if re.fullmatch(r"\d{4}-\d\d-\d\d", text) else None
    except ValueError:
        return None

def load(folder):
    """Read everything and collect every problem, so the office sees them all at once."""
    errors = []
    data = {name: read(folder, name, errors) for name in COLUMNS}
    if errors:
        return data, errors

    def bad(file, row, message):
        errors.append(f"{file}.csv, row {row}: {message}")

    for file, key in (("jetties", "id"), ("notices", "id"), ("strings", "key")):
        seen = {}
        for n, r in data[file]:
            if r[key] in seen:
                bad(file, n, f"'{r[key]}' is already used in row {seen[r[key]]}. Give each row its own {key}.")
            seen.setdefault(r[key], n)

    for n, r in data["jetties"]:
        for column, language in (("name_en", "English"), ("name_hi", "Hindi")):
            if not r[column]:
                bad("jetties", n, f"jetty '{r['id']}' has no {language} name. Type it in the {column} column.")
        if r["has_ramp"] not in ("yes", "no"):
            bad("jetties", n, "has_ramp must be yes or no.")

    ids = {r["id"] for _, r in data["jetties"]}
    pairs = {}
    for n, r in data["fares"]:
        for column in ("from", "to"):
            if r[column] not in ids:
                bad("fares", n, f"there is no jetty '{r[column]}'. Use an id from jetties.csv.")
        for column in ("adult_inr", "child_inr"):
            if not re.fullmatch(r"[0-9]+", r[column]):
                bad("fares", n, f"{column} must be a whole number of rupees, such as 15.")
        pair = (r["from"], r["to"])
        if pair in pairs:
            bad("fares", n, f"the fare from {pair[0]} to {pair[1]} is already in row {pairs[pair]}. Keep only one.")
        pairs.setdefault(pair, n)

    for n, r in data["routes"]:
        if r["jetty_id"] not in ids:
            bad("routes", n, f"there is no jetty '{r['jetty_id']}'. Use an id from jetties.csv.")

    for n, r in data["notices"]:
        first, last = date_of(r["from"]), date_of(r["until"])
        if not first or not last:
            bad("notices", n, "write both dates as year-month-day, such as 2026-12-31.")
        elif last < first:
            bad("notices", n, f"the notice ends ({r['until']}) before it starts ({r['from']}). Check the two dates.")
        for column, language in (("text_en", "English"), ("text_hi", "Hindi")):
            if not r[column]:
                bad("notices", n, f"the {language} text is missing. Type it in the {column} column.")
        if r["level"] not in ("info", "warning"):
            bad("notices", n, "level must be info or warning.")

    for n, r in data["strings"]:
        for column, language in (("en", "English"), ("hi", "Hindi")):
            if not r[column]:
                bad("strings", n, f"'{r['key']}' has no {language} text. Type it in the {column} column.")
    keys = {r["key"] for _, r in data["strings"]}
    errors += [f"strings.csv: the row '{k}' is missing. Add it back." for k in NEEDED if k not in keys]

    pages = {p.name.split(".")[0] for p in (folder / "pages").glob("*.md")}
    for name in sorted(pages):
        for lang in LANGS:
            path = folder / "pages" / f"{name}.{lang}.md"
            if not path.exists():
                errors.append(f"pages/{path.name}: this page is missing in one language. Add the file.")
                continue
            for number, line in enumerate(path.read_text(encoding="utf-8-sig").splitlines(), 1):
                for target in re.findall(r"\]\(([^)]+)\)", line):
                    if target not in pages | {"fares"}:
                        errors.append(f"pages/{path.name}, line {number}: the link goes to '{target}', which is not a page. Fix or remove the link.")
    return data, errors

def esc(text):
    return html.escape(text, quote=True)

def nice_date(day, lang):
    return f"{day.day} {MONTHS[lang][day.month - 1]} {day.year}"

def table(headings, rows):
    head = "".join(f'<th scope="col">{esc(h)}</th>' for h in headings)
    body = "".join("<tr>" + "".join(f"<td>{esc(c)}</td>" for c in row) + "</tr>\n" for row in rows)
    return f'<div class="scroll"><table><thead><tr>{head}</tr></thead>\n<tbody>\n{body}</tbody></table></div>'

def frame(t, lang, page, title, body, today):
    """The one frame every page shares: menu, language link and footer."""
    menu = "".join(
        f'<a href="{name}.html"{" aria-current=\"page\"" if name == page else ""}>{esc(t[key])}</a>'
        for name, key in (("index", "nav.home"), ("fares", "nav.fares"), ("jetties", "nav.jetties")))
    other = "hi" if lang == "en" else "en"
    return f"""<!doctype html>
<html lang="{lang}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)} | Nadipaar</title>
<meta name="description" content="{esc(title)}. {esc(t['home.lead'])}">
<link rel="stylesheet" href="../style.css">
</head>
<body>
<a class="skip" href="#main">{esc(t['skip'])}</a>
<header><nav>{menu}<a class="lang" href="../{other}/{page}.html" lang="{other}">{esc(t['lang.other'])}</a></nav></header>
<main id="main">
<h1>{esc(title)}</h1>
{body}
</main>
<footer><p>{esc(t['footer.text'])}</p><p>{esc(t['updated'].replace('{date}', nice_date(today, lang)))}</p></footer>
</body>
</html>
"""

def build(data, out, today):
    temp = out.with_name(out.name + ".new")
    shutil.rmtree(temp, ignore_errors=True)
    for lang in LANGS:
        t = {r["key"]: r[lang] for _, r in data["strings"]}
        names = {r["id"]: r[f"name_{lang}"] for _, r in data["jetties"]}
        notices = ""
        for _, n in data["notices"]:
            if date_of(n["from"]) <= today <= date_of(n["until"]):
                until = t["notice.until"].replace("{date}", nice_date(date_of(n["until"]), lang))
                notices += f'<div class="notice {n["level"]}"><p>{esc(n[f"text_{lang}"])}</p><small>{esc(until)}</small></div>\n'
        pages = {
            "index": (t["home.title"], f'<p>{esc(t["home.lead"])}</p>\n<h2>{esc(t["nav.notices"])}</h2>\n'
                      + (notices or f'<p>{esc(t["notice.none"])}</p>')),
            "fares": (t["nav.fares"], table(
                [t[k] for k in ("fares.from", "fares.to", "fares.adult", "fares.child")],
                [[names[r["from"]], names[r["to"]], "₹" + r["adult_inr"], "₹" + r["child_inr"]] for _, r in data["fares"]])),
            "jetties": (t["nav.jetties"], table(
                [t[k] for k in ("jetty.name", "jetty.ramp", "jetty.window")],
                [[names[r["id"]], t[r["has_ramp"]],
                  t["no"] if r["ticket_window"] == "none" else r["ticket_window"]] for _, r in data["jetties"]])),
        }
        (temp / lang).mkdir(parents=True)
        for page, (title, body) in pages.items():
            (temp / lang / f"{page}.html").write_text(frame(t, lang, page, title, body, today), encoding="utf-8")
    shutil.copy(Path(__file__).with_name("style.css"), temp / "style.css")
    (temp / "index.html").write_text(
        '<!doctype html>\n<html lang="en"><meta charset="utf-8"><title>Nadipaar Ferries</title>\n'
        '<meta http-equiv="refresh" content="0; url=en/index.html">\n'
        '<p><a href="en/index.html">English</a> <a href="hi/index.html" lang="hi">हिन्दी</a></p></html>\n', encoding="utf-8")
    shutil.rmtree(out, ignore_errors=True)
    temp.rename(out)

def main(argv=None):
    parser = argparse.ArgumentParser(description="Build the Nadipaar website.")
    parser.add_argument("--date", help="pretend today is this date (year-month-day)")
    parser.add_argument("--content", default="content")
    parser.add_argument("--out", default="site")
    args = parser.parse_args(argv)
    india_today = dt.datetime.now(dt.timezone(dt.timedelta(hours=5, minutes=30))).date()
    today = date_of(args.date) if args.date else india_today
    if not today:
        print("--date must look like 2026-12-31")
        return 2
    data, errors = load(Path(args.content))
    if errors:
        print(f"The website was NOT changed. Please fix {len(errors)} problem(s):\n")
        print("\n".join(f"- {e}" for e in errors))
        return 1
    build(data, Path(args.out), today)
    print(f"Website built in '{args.out}' for {nice_date(today, 'en')}.")
    return 0

if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
