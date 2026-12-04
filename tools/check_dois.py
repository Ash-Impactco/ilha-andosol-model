"""Check every DOI in models/references.py against its registration agency (Crossref, else DataCite).

    .venv/bin/python tools/check_dois.py

For each reference with a DOI the registered title and year are fetched and compared with ours. Crossref
is asked first; if it has no record, doi.org is asked which agency registered the DOI and DataCite is
queried when it is the one. The result goes to data/derived/doi_check.csv, which the report's
verification table reads. Status values:

    match            at least 80% of the words of the registered title are in our citation and the year
                     agrees (within one year). DataCite records of older journal articles carry the year
                     the article was put online, not the year of the printed volume; for those the year
                     is taken from the record's series information and the `note` column says so
    title differs    the DOI resolves to a work with a different title
    year differs     title agrees, year does not
    not found        neither Crossref nor DataCite has a record for this DOI
    not checked      the request failed (network); rerun

Only the DOI itself is sent, with a generic User-Agent: no personal data leaves the machine.
"""
from __future__ import annotations

import csv
import json
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "models"))
from references import REF  # noqa: E402

UA = "erw-planning-model/0.1 (reference check)"
OUT = ROOT / "data" / "derived" / "doi_check.csv"
DOI = re.compile(r"doi:\s*(10\.\d{4,9}/[^\s\]]+)", re.I)
STOP = {"a", "an", "and", "as", "at", "by", "for", "from", "in", "is", "of", "on", "the", "to", "with", "do", "why"}
FIELDS = ["key", "doi", "agency", "status", "registered_title", "registered_year", "word_overlap", "note"]


def words(t):
    t = re.sub(r"<[^>]+>", " ", t or "").lower()
    t = t.replace("u.s.", "us").replace("são", "sao")
    return {w for w in re.findall(r"[a-z0-9]+", t) if w not in STOP}


def our_year(citation):
    m = re.search(r"\((\d{4})\)", citation)
    return int(m.group(1)) if m else None


def get_json(url):
    last = None
    for attempt in range(3):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=30) as r:
                return json.load(r), None
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return None, "not found"
            last = f"HTTP {e.code}"
        except Exception as e:  # timeouts, rate limits, no network
            last = type(e).__name__
        time.sleep(2 * (attempt + 1))
    return None, f"not checked ({last})"


def fetch(doi):
    """(title, year, agency, series, error) for one DOI; `series` is DataCite's series information, if any."""
    q = urllib.parse.quote(doi)
    msg, err = get_json("https://api.crossref.org/works/" + q)
    if msg is not None:
        m = msg["message"]
        parts = (m.get("issued", {}).get("date-parts") or [[None]])[0]
        return (m.get("title") or [""])[0], (parts[0] if parts else None), "Crossref", "", None
    if err != "not found":
        return None, None, "", "", err
    ra, err2 = get_json("https://doi.org/doiRA/" + q)
    agency = (ra[0].get("RA") if ra else None) or ""
    if agency == "DataCite":
        msg, err3 = get_json("https://api.datacite.org/dois/" + q)
        if msg is not None:
            a = msg["data"]["attributes"]
            series = [str((a.get("container") or {}).get("firstPage") or "")]
            series += [str(d.get("description") or "") for d in (a.get("descriptions") or [])
                       if d.get("descriptionType") == "SeriesInformation"]
            return ((a.get("titles") or [{}])[0].get("title", ""), a.get("publicationYear"), "DataCite",
                    " ".join(x for x in series if x), None)
        return None, None, agency, "", err3
    return None, None, agency, "", ("not found" if err2 in (None, "not found") else err2)


def check(key, citation, doi):
    title, year, agency, series, err = fetch(doi)
    if err is not None:
        return dict(key=key, doi=doi, agency=agency, status=err, registered_title="", registered_year="", word_overlap="", note="")
    ours, theirs = words(citation), words(title)
    overlap = len(ours & theirs) / max(len(theirs), 1)
    cited, note = our_year(citation), ""
    if overlap < 0.8:
        status = "title differs"
    elif year is not None and cited is not None and abs(int(year) - cited) > 1:
        if agency == "DataCite" and re.search(rf"\b{cited}\b", series):
            status = "match"
            note = (f"DataCite gives {year}, the year the article was put online; the series information in the same "
                    f"record gives the printed volume as {cited}")
        else:
            status = "year differs"
    else:
        status = "match"
    return dict(key=key, doi=doi, agency=agency, status=status,
                registered_title=re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", title)).strip(),
                registered_year=year or "", word_overlap=round(overlap, 2), note=note)


def main():
    rows = []
    for key, citation in REF.items():
        m = DOI.search(citation)
        if not m:
            continue
        rows.append(check(key, citation, m.group(1).rstrip(".,;")))
        print(f"{rows[-1]['status']:<28} {rows[-1]['agency']:<9} {key:<20} {rows[-1]['doi']}")
        time.sleep(1.0)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with OUT.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        w.writeheader()
        w.writerows(rows)
    ok = sum(r["status"] == "match" for r in rows)
    print(f"{ok} of {len(rows)} DOIs match; written to {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
