import refresh_data as r
from datetime import datetime, timezone
import csv,json
from pathlib import Path
q = """
SELECT DISTINCT ?film ?title ?released ?budget ?gross ?genreLabel ?budgetStatement ?grossStatement ?ip WHERE {
  ?grossStatement pq:P3005 wd:Q13780930; a wikibase:BestRank; psv:P2142 ?grossNode.
  ?film p:P2142 ?grossStatement; p:P2130 ?budgetStatement; wdt:P31 wd:Q11424; wdt:P577 ?released; wdt:P136 ?genre.
  ?budgetStatement a wikibase:BestRank; psv:P2130 ?budgetNode.
  ?budgetNode wikibase:quantityAmount ?budget; wikibase:quantityUnit wd:Q4917.
  ?grossNode wikibase:quantityAmount ?gross; wikibase:quantityUnit wd:Q4917.
  FILTER(?released >= "2000-01-01T00:00:00Z"^^xsd:dateTime && ?released < "2024-01-01T00:00:00Z"^^xsd:dateTime && ?budget > 0 && ?gross > 0)
  ?film rdfs:label ?title. FILTER(LANG(?title)="en")
  ?genre rdfs:label ?genreLabel. FILTER(LANG(?genreLabel)="en")
  BIND(EXISTS { ?film (wdt:P179|wdt:P155|wdt:P144) ?related } AS ?ip)
}
"""
r.query=lambda start,end:q
print("Querying explicitly worldwide gross statements",flush=True)
raw=r.fetch(2000,2024)
now=datetime.now(timezone.utc).isoformat()
rows=r.normalize(raw,now)
print("Raw bindings",len(raw),"normalized",len(rows),flush=True)
split=[sum(x["year"]<=2017 for x in rows),sum(2018<=x["year"]<=2020 for x in rows),sum(x["year"]>=2021 for x in rows)]
print("Split",split,flush=True)
if min(split)<5: raise RuntimeError("Insufficient explicitly worldwide records")
with (r.ROOT/"data"/"wikidata_worldwide.csv").open("w",encoding="utf-8",newline="") as f:
    w=csv.DictWriter(f,fieldnames=r.FIELDS); w.writeheader(); w.writerows(rows)
(r.ROOT/"data"/"wikidata_worldwide_provenance.json").write_text(json.dumps({"source":r.ENDPOINT,"query":q,"retrieved_utc":now,"rows":len(rows),"split":split,"license":"CC0","limitations":["World scope explicit via P3005 Q13780930","Community-maintained, not audited","USD only","Conflicting amounts excluded","Earliest available release date; date precision not screened in this query","IP is a recorded relation proxy"]},indent=2),encoding="utf-8")
