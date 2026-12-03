"""Look up a bibliographic query or a DOI in Crossref (no personal data sent)."""
import json, sys, time, urllib.parse, urllib.request

UA = "erw-planning-model/0.1 (literature check)"

def get(url):
    for attempt in range(4):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=30) as r:
                return json.load(r)
        except Exception as e:  # rate limits or timeouts
            time.sleep(3 * (attempt + 1))
            err = e
    raise err

def query(q, rows=3):
    url = "https://api.crossref.org/works?" + urllib.parse.urlencode(
        {"query.bibliographic": q, "rows": rows,
         "select": "DOI,title,author,container-title,volume,page,issued"})
    return get(url)["message"]["items"]

def doi(d):
    return get("https://api.crossref.org/works/" + urllib.parse.quote(d))["message"]

def fmt(it):
    au = ", ".join(a.get("family", "") for a in it.get("author", [])[:5])
    return f"{it.get('DOI')} | {(it.get('title') or [''])[0][:110]} | {(it.get('container-title') or [''])[0]} {it.get('volume')} {it.get('page')} {it.get('issued',{}).get('date-parts')} | {au}"

if __name__ == "__main__":
    for q in sys.argv[1:]:
        if q.startswith("10."):
            print(fmt(doi(q)))
        else:
            for it in query(q):
                print(fmt(it))
        print()
        time.sleep(1.5)
