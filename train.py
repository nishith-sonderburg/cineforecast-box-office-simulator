"""Train a transparent pre-release revenue model and export browser inference."""
import csv
import json
import math
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parent
GENRES = ("Action", "Animation", "Comedy", "Drama", "Fantasy", "Horror", "Sci-Fi")

def load_movies():
    with (ROOT / "data/movies.csv").open(encoding="utf-8-sig", newline="") as handle:
        rows = list(csv.DictReader(handle))
    seen = set()
    for r in rows:
        for key in ("year", "month", "franchise"):
            r[key] = int(r[key])
        for key in ("budget", "gross"):
            r[key] = float(r[key])
        if not (r["genre"] in GENRES and 1 <= r["month"] <= 12 and r["budget"] > 0
                and r["gross"] > 0 and r["franchise"] in (0, 1)):
            raise ValueError(f"Invalid film: {r}")
        key = (r["title"], r["year"])
        if key in seen:
            raise ValueError(f"Duplicate film: {key}")
        seen.add(key)
    return sorted(rows, key=lambda r: (r["year"], r["month"], r["title"]))

def features(r):
    angle = 2 * math.pi * (r["month"] - 1) / 12
    return [math.log1p(r["budget"]), (r["year"] - 2000) / 10,
            math.sin(angle), math.cos(angle), r["franchise"],
            *[int(r["genre"] == g) for g in GENRES]]

def target(rows):
    return np.array([r["gross"] for r in rows], dtype=float)

def fit(rows, alpha):
    x, y = np.array([features(r) for r in rows]), np.log1p(target(rows))
    mean, scale = x.mean(axis=0), x.std(axis=0)
    scale[scale < 1e-9] = 1
    z = (x - mean) / scale
    weights = np.linalg.solve(z.T @ z + alpha * np.eye(z.shape[1]), z.T @ (y - y.mean()))
    return {"kind":"ridge", "alpha":alpha, "mean":mean.tolist(), "scale":scale.tolist(),
            "weights":weights.tolist(), "intercept":float(y.mean())}

def predict(m, rows):
    if m["kind"] == "baseline":
        return np.array([r["budget"] * m["ratio"] for r in rows])
    x = np.array([features(r) for r in rows])
    return np.maximum(0, np.expm1((x-m["mean"])/m["scale"] @ m["weights"] + m["intercept"]))

def metrics(y, p):
    e = p-y
    return {"mae":float(np.mean(abs(e))), "rmse":float(np.sqrt(np.mean(e**2))),
            "r2":float(1-np.sum(e**2)/np.sum((y-y.mean())**2))}

def build(rows):
    tr = [r for r in rows if r["year"] <= 2017]
    va = [r for r in rows if 2018 <= r["year"] <= 2020]
    te = [r for r in rows if r["year"] >= 2021]
    if min(map(len,(tr,va,te))) < 5:
        raise ValueError("At least five films needed in each split.")
    models = [{"kind":"baseline", "ratio":float(np.median([r["gross"]/r["budget"] for r in tr]))}]
    models += [fit(tr, a) for a in (0.1,1,10,100)]
    scores = [metrics(target(va), predict(m,va)) for m in models]
    best = min(range(len(models)), key=lambda i:scores[i]["mae"])
    model = models[best]
    residual = np.log1p(target(va))-np.log1p(predict(model,va))
    lo, hi = np.quantile(residual,[.1,.9])
    p = predict(model,te)
    lower = np.maximum(0,np.expm1(np.log1p(p)+lo))
    upper = np.maximum(0,np.expm1(np.log1p(p)+hi))
    comparison = [{"name":"Budget multiple" if m["kind"]=="baseline" else f"Ridge (alpha={m['alpha']})",
                   "validation":scores[i], "test":metrics(target(te),predict(m,te)), "selected":i==best}
                  for i,m in enumerate(models)]
    fixture = {"budget":100,"year":2023,"month":7,"genre":"Action","franchise":1}
    return {"model":model, "name":comparison[best]["name"],"genres":GENRES,
            "counts":{"all":len(rows),"train":len(tr),"validation":len(va),"test":len(te)},
            "range":{"budgetMin":min(r["budget"] for r in tr),"budgetMax":max(r["budget"] for r in tr),"yearMax":2017},
            "interval":{"low":float(lo),"high":float(hi),"coverage":float(np.mean((target(te)>=lower)&(target(te)<=upper)))},
            "metrics":metrics(target(te),p),"comparison":comparison,
            "holdout":[{"title":r["title"],"year":r["year"],"actual":r["gross"],"predicted":float(v),"source_url":r["source_url"]} for r,v in zip(te,p)],
            "fixture":{"input":fixture,"prediction":float(predict(model,[fixture])[0])}}

def alternative_model(rows, bundle, kind="ridge"):
    """Expose the strongest validation-ranked ridge candidate for exploration."""
    tr = [r for r in rows if r["year"] <= 2017]
    va = [r for r in rows if 2018 <= r["year"] <= 2020]
    te = [r for r in rows if r["year"] >= 2021]
    candidates = [(fit(tr, a), a) for a in (0.1, 1, 10, 100)]
    model, alpha = min(candidates, key=lambda pair: metrics(target(va), predict(pair[0], va))["mae"])
    if kind == "baseline":
        model = {"kind":"baseline", "ratio":float(np.median([r["gross"]/r["budget"] for r in tr]))}
    residual = np.log1p(target(va)) - np.log1p(predict(model, va))
    lo, hi = np.quantile(residual, [.1, .9])
    p = predict(model, te)
    lower = np.maximum(0, np.expm1(np.log1p(p) + lo))
    upper = np.maximum(0, np.expm1(np.log1p(p) + hi))
    fixture = bundle["fixture"]["input"]
    return {"model": model, "name": "Budget multiple" if kind == "baseline" else f"Ridge (alpha={alpha})",
            "interval": {"low": float(lo), "high": float(hi),
                         "coverage": float(np.mean((target(te) >= lower) & (target(te) <= upper)))},
            "metrics": metrics(target(te), p),
            "holdout": [{"title": r["title"], "year": r["year"], "actual": r["gross"],
                         "predicted": float(v), "source_url": r["source_url"]} for r, v in zip(te, p)],
            "fixture": {"input": fixture, "prediction": float(predict(model, [fixture])[0])}}

def main():
    rows = load_movies()
    bundle = build(rows)
    bundle["ridge"] = alternative_model(rows, bundle)
    bundle["baseline"] = alternative_model(rows, bundle, "baseline")
    bundle["provenance"] = json.loads((ROOT / "data/provenance.json").read_text(encoding="utf-8"))
    (ROOT / "docs/model-data.js").write_text("/* Generated by train.py */\nglobalThis.CINE_MODEL = "+json.dumps(bundle,allow_nan=False,indent=2)+";\n",encoding="utf-8")
    print(json.dumps({k:bundle[k] for k in ("name","counts","metrics","interval")},indent=2))

if __name__ == "__main__":
    main()
