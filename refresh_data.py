"""Download auditable historical film financial statements from Wikidata.

Run manually with an internet connection. Does not replace the existing dataset.
Wikidata is community-maintained; its statements are not audited studio accounts.
"""
import csv
import json
import re
import time
from collections import defaultdict
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError

ROOT = Path(__file__).resolve().parent
ENDPOINT = "https://query.wikidata.org/sparql"
GENRES = {
    "Animation": ("animat", "anime"),
    "Horror": ("horror",),
    "Sci-Fi": ("science fiction", "sci-fi"),
    "Fantasy": ("fantasy",),
    "Action": ("action", "martial arts", "superhero"),
    "Comedy": ("comedy",),
    "Drama": ("drama",),
}
FIELDS = ("title", "year", "month", "genre", "budget", "gross", "franchise",
          "source_id", "source_url", "budget_statement", "gross_statement",
          "budget_reference", "gross_reference", "retrieved_utc")

def query(start, end):
    return """
SELECT DISTINCT ?film ?title ?released ?budget ?gross ?genreLabel ?budgetStatement ?grossStatement ?ip ?budgetReference ?grossReference WHERE {
  ?film wdt:P31 wd:Q11424;
        p:P2130 ?budgetStatement;
        p:P2142 ?grossStatement;
        p:P577 ?dateStatement;
        wdt:P136 ?genre.
  ?budgetStatement a wikibase:BestRank; psv:P2130 ?budgetNode.
  ?grossStatement a wikibase:BestRank; psv:P2142 ?grossNode.
  ?budgetNode wikibase:quantityAmount ?budget; wikibase:quantityUnit wd:Q4917.
  ?grossNode wikibase:quantityAmount ?gross; wikibase:quantityUnit wd:Q4917.
  ?dateStatement a wikibase:BestRank; psv:P577 ?dateNode.
  ?dateNode wikibase:timeValue ?released; wikibase:timePrecision ?precision.
  FILTER(?precision >= 10 && ?budget > 0 && ?gross > 0)
  FILTER(?released >= "%s-01-01T00:00:00Z"^^xsd:dateTime && ?released < "%s-01-01T00:00:00Z"^^xsd:dateTime)
  FILTER NOT EXISTS { ?grossStatement pq:P17 ?country. }
  FILTER NOT EXISTS { ?grossStatement pq:P1001 ?jurisdiction. }
  FILTER NOT EXISTS { ?grossStatement pq:P276 ?location. }
  ?film rdfs:label ?title. FILTER(LANG(?title)="en")
  ?genre rdfs:label ?genreLabel. FILTER(LANG(?genreLabel)="en")
  BIND(EXISTS { ?film (wdt:P179|wdt:P155|wdt:P144) ?related } AS ?ip)
  OPTIONAL { ?budgetStatement prov:wasDerivedFrom/pr:P854 ?budgetReference. }
  OPTIONAL { ?grossStatement prov:wasDerivedFrom/pr:P854 ?grossReference. }
}
""" % (start, end)

def fetch(start, end):
    payload = urlencode({"query": query(start, end), "format": "json"}).encode()
    request = Request(ENDPOINT, data=payload, headers={
        "Accept": "application/sparql-results+json",
        "User-Agent": "CineForecastAcademic/1.0 (educational film data import)",
        "Content-Type": "application/x-www-form-urlencoded",
    })
    for attempt in range(3):
        try:
            with urlopen(request, timeout=90) as response:
                return json.load(response)["results"]["bindings"]
        except (HTTPError, URLError, TimeoutError) as error:
            if attempt == 2:
                raise RuntimeError(f"Source request failed for {start}-{end-1}: {error}") from error
            time.sleep(5 * (attempt + 1))
    raise AssertionError("Unreachable")

def value(record, key):
    return record.get(key, {}).get("value", "")

def normalize(records, retrieved):
    grouped = defaultdict(list)
    for record in records:
        qid = value(record, "film").rsplit("/", 1)[-1]
        if re.fullmatch(r"Q[0-9]+", qid):
            grouped[qid].append(record)
    output = []
    for qid, group in sorted(grouped.items()):
        try:
            budgets = {Decimal(value(r, "budget")) for r in group}
            grosses = {Decimal(value(r, "gross")) for r in group}
        except InvalidOperation:
            continue
        # Never arbitrarily choose among conflicting reported amounts.
        if len(budgets) != 1 or len(grosses) != 1:
            continue
        budget, gross = next(iter(budgets)), next(iter(grosses))
        if not (budget.is_finite() and gross.is_finite() and budget > 0 and gross > 0):
            continue
        dates = sorted({value(r, "released") for r in group if re.match(r"^[0-9]{4}-[0-9]{2}-", value(r, "released"))})
        if not dates:
            continue
        year, month = int(dates[0][:4]), int(dates[0][5:7])
        if not 2000 <= year <= 2023 or not 1 <= month <= 12:
            continue
        tags = " ".join(sorted({value(r, "genreLabel").lower() for r in group}))
        genre = next((name for name, terms in GENRES.items() if any(term in tags for term in terms)), None)
        if genre is None:
            continue
        titles = sorted({value(r, "title") for r in group if value(r, "title")})
        if not titles:
            continue
        output.append({
            "title": titles[0], "year": year, "month": month, "genre": genre,
            "budget": str(budget / Decimal(1000000)), "gross": str(gross / Decimal(1000000)),
            "franchise": int(any(value(r, "ip") == "true" for r in group)),
            "source_id": qid, "source_url": "https://www.wikidata.org/wiki/" + qid,
            **{key: " | ".join(sorted({value(r, var) for r in group if value(r, var)}))
               for key, var in (("budget_statement", "budgetStatement"), ("gross_statement", "grossStatement"),
                                ("budget_reference", "budgetReference"), ("gross_reference", "grossReference"))},
            "retrieved_utc": retrieved,
        })
    # The existing model requires a unique title/year. Exclude collisions.
    counts = defaultdict(int)
    for row in output:
        counts[(row["title"], row["year"])] += 1
    return sorted((r for r in output if counts[(r["title"], r["year"])] == 1),
                  key=lambda r: (r["year"], r["month"], r["title"]))

def main():
    records = []
    retrieved = datetime.now(timezone.utc).isoformat()
    for start in range(2000, 2024, 4):
        end = min(start + 4, 2024)
        print(f"Retrieving {start}-{end-1}...", flush=True)
        records.extend(fetch(start, end))
        time.sleep(1)
    rows = normalize(records, retrieved)
    split = [sum(r["year"] <= 2017 for r in rows),
             sum(2018 <= r["year"] <= 2020 for r in rows),
             sum(r["year"] >= 2021 for r in rows)]
    if min(split) < 5:
        raise RuntimeError(f"Insufficient usable data: {split}; original dataset left unchanged.")
    directory = ROOT / "data"
    csv_path = directory / "wikidata_movies.csv"
    temporary = csv_path.with_suffix(".tmp")
    with temporary.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(rows)
    temporary.replace(csv_path)
    metadata = {
        "source": ENDPOINT, "retrieved_utc": retrieved, "years": [2000, 2023],
        "rows": len(rows), "split": split, "raw_result_bindings": len(records),
        "limitations": [
            "Community-maintained statements; not independently audited.",
            "Explicit USD only; no invented exchange conversions.",
            "Known location-qualified grosses excluded; worldwide scope not independently guaranteed.",
            "Ambiguous monetary amounts and unmapped genres excluded.",
            "Earliest eligible reported date used; festival dates and re-releases may differ.",
            "IP flag means recorded series/predecessor/adaptation relation; absence does not prove originality.",
            "This is a retrieval-time snapshot of historical data, not a real-time ticket sales feed."
        ],
    }
    (directory / "wikidata_provenance.json").write_text(json.dumps(metadata, indent=2), encoding="utf-8")
    print(json.dumps(metadata, indent=2), flush=True)
    print("Candidate dataset saved; existing project dataset is unchanged.")

if __name__ == "__main__":
    main()
