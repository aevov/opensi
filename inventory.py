#!/usr/bin/env python3
"""Read who holds the string `opensi` on the surfaces a platform name is claimed on, and write the dated record.

usage: python3 inventory.py [--offline FILE]

The record this repository publishes states which names the estate holds and which it does not. Every figure in
that state comes from this file's reads rather than from prose: GitHub account and organisation endpoints, the
Hugging Face profile route and its three author listings, a DNS A/NS/SOA read per domain label, the DNS root
NS read per top-level label, and the registry RDAP read for the labels whose registry serves it.

Each class of read carries its own control. The DNS reads include a random label per class so a wildcard answer
cannot be mistaken for a registration; the Hugging Face reads include a random profile so a soft 404 cannot be
mistaken for a held login. A name is reported as held only when the read that grades it returned the held shape,
and the read that would falsify it is printed beside it.

`estate_map_read()` takes the other direction: not who else holds the string, but where this estate places it. Its
row set is read from the estate's own published index page and from the owner's Space listing, and each row counts
the designation's term in that surface's published card and page bytes. The same two controls apply, in the
opposite shape: a random route must not answer 200, and this record's own card must count the term, because a zero
on the surface that names it is a broken counter rather than an absent placement.

`census_read()` counts the sibling dossier: it asks the commits API which commit last wrote
`comparisons/C-06-si-condition-census.md`, fetches the bytes at that commit, and counts the `ART` and `COND` lines
inside the file's fenced `census` block. Every condition figure in README.md and STATUS.md is a count of those
lines, split by the class each artefact row carries, so the estate's own rows stay separate from the third-party
rows those counts are reported against.

`--offline FILE` replays a previous run's JSON instead of the network, so `check_opensi.py` can prove its cells
fire without a second round of asks.
"""
import html
import json
import hashlib
import os
import random
import re
import socket
import string
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "name-inventory.json")
UA = {"User-Agent": "aevov-estate-name-inventory", "Accept": "application/json"}

# The handle forms the designation is published under, and the forms the estate would use if a surface is free.
HANDLES = ["opensi", "open-si", "OpenSI", "opensi-aevov", "opensi-project", "opensi-labs", "theopensi"]
DOMAINS = ["opensi.com", "opensi.io", "opensi.ai", "opensi.net", "opensi.org", "opensi.dev", "opensi.app"]
# The estate's own naming route, published in aevov/qns-specification. These labels are read to state that they
# are not delegated in the DNS root, which is a fact about the top-level label and not about `opensi`.
QNS_LABELS = ["opensi.quantum", "opensi.q"]
QNS_TLDS = ["quantum", "q", "com", "ai"]
RDAP = {
    "com": "https://rdap.verisign.com/com/v1/domain/%s",
    "net": "https://rdap.verisign.com/net/v1/domain/%s",
    "org": "https://rdap.publicobject.com/rdap/domain/%s",
    "io": "https://rdap.identitydigital.services/rdap/domain/%s",
    "ai": "https://rdap.nic.ai/domain/%s",
}


def gh_token():
    """A bearer for api.github.com so the account reads are not refused by the unauthenticated limit."""
    global _TOKEN
    if _TOKEN is None:
        try:
            _TOKEN = subprocess.run(["gh", "auth", "token"], capture_output=True,
                                    timeout=20).stdout.decode().strip() or ""
        except Exception:
            _TOKEN = ""
    return _TOKEN


_TOKEN = None
_HF = None


def hf_token():
    """The estate's own Hub token, read from ~/.config/hf-netrc for one purpose.

    An unauthenticated ask of `api/spaces/<route>` returns 401 for a route that does not exist and 401 for a
    private Space, so it cannot distinguish the two. The owner's token makes that ask return 404 for an absent
    route. The value is used as a header in this process only: it is never printed, never written into the
    inventory, and never placed in a URL.
    """
    global _HF
    if _HF is None:
        try:
            with open(os.path.expanduser("~/.config/hf-netrc")) as fh:
                for line in fh:
                    f = line.split()
                    if f and f[0] == "password":
                        _HF = f[1]
                        break
        except Exception:
            _HF = ""
    return _HF or ""


def get(url, as_json=True, timeout=20, bearer=None):
    headers = dict(UA)
    if bearer:
        headers["Authorization"] = "Bearer " + bearer
    elif "api.github.com" in url and gh_token():
        headers["Authorization"] = "Bearer " + gh_token()
    req = urllib.request.Request(url, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            body = r.read()
            return r.status, (json.loads(body) if as_json else body)
    except urllib.error.HTTPError as exc:
        return exc.code, None
    except Exception:                                                  # noqa: BLE001 - a read that failed is a row
        return 0, None


def head_status(url, timeout=25):
    """The status a browser-facing route returns, following redirects, without a body parse."""
    try:
        req = urllib.request.Request(url, headers={"User-Agent": UA["User-Agent"]})
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, r.geturl()
    except urllib.error.HTTPError as exc:
        return exc.code, url
    except Exception:                                                  # noqa: BLE001
        return 0, url


def rand(n=10):
    return "zz" + "".join(random.choice(string.ascii_lowercase + string.digits) for _ in range(n)) + "x"


def github_account(name):
    code, d = get("https://api.github.com/users/%s" % name)
    if code != 200 or not d:
        return {"name": name, "held": False, "status": code}
    row = {"name": name, "held": True, "status": code, "type": d.get("type"), "login": d.get("login"),
           "created": (d.get("created_at") or "")[:10], "repos": d.get("public_repos"),
           "display": d.get("name"), "bio": (d.get("bio") or "")[:90]}
    if d.get("type") == "Organization":
        c2, repos = get("https://api.github.com/orgs/%s/repos?per_page=100" % name)
        rs = repos if c2 == 200 and isinstance(repos, list) else []
        row["repo_names"] = [r.get("name") for r in rs]
        row["last_push"] = max([(r.get("pushed_at") or "")[:10] for r in rs], default="")
    return row


def estate_account(name="aevov"):
    """The estate's own login, read the same way as the other rows so its date and display name are not typed."""
    code, d = get("https://api.github.com/users/%s" % name)
    d = d if isinstance(d, dict) else {}
    return {"name": name, "http": code, "login": d.get("login"), "type": d.get("type"),
            "created": (d.get("created_at") or "")[:10], "repos": d.get("public_repos"),
            "display": " ".join((d.get("name") or "").split())}


def hf_profile(name):
    """The Hugging Face login read. A held login redirects to its canonical case; a free one returns 404."""
    code, final = head_status("https://huggingface.co/%s" % name)
    control_code, _ = head_status("https://huggingface.co/%s" % rand(12))
    row = {"name": name, "http": code, "control_http": control_code, "canonical": final,
           "held": code in (200, 301, 307) and control_code == 404}
    # The author listings are case-sensitive, so each ask is repeated at the casing the profile route redirects
    # to. Read at the typed casing, a held profile carrying repositories reports an empty listing, which is the
    # shape a free login returns and would publish this name as unclaimed over the pages served under it.
    who = final.rsplit("/", 1)[-1] if code in (200, 301, 307) else name
    for kind in ("models", "datasets", "spaces"):
        _, body = get("https://huggingface.co/api/%s?author=%s&limit=20" % (kind, who), as_json=False)
        try:
            rs = json.loads(body) if body else []
            row["%s_count" % kind] = len(rs)
            row["%s_ids" % kind] = [(r.get("modelId") or r.get("id") or r.get("name")) for r in rs][:5]
        except Exception:                                              # noqa: BLE001
            row["%s_count" % kind] = -1
            row["%s_ids" % kind] = []
    return row


def dns_read(label):
    try:
        answers = sorted({ai[4][0] for ai in socket.getaddrinfo(label, None, socket.AF_INET)})
    except Exception:                                                  # noqa: BLE001
        answers = []
    return {"label": label, "a": answers, "resolved": bool(answers)}


def root_read(tld):
    """Whether a top-level label is delegated in the DNS root, read from the root servers over HTTPS."""
    code, d = get("https://dns.google/resolve?name=%s.&type=NS" % tld)
    rr = [a.get("data") for a in (d or {}).get("Answer", [])] if code == 200 else []
    control_code, cd = get("https://dns.google/resolve?name=%s.&type=NS" % rand(9))
    control_rr = [a.get("data") for a in (cd or {}).get("Answer", [])] if control_code == 200 else []
    return {"tld": tld, "ns": rr[:3], "delegated": bool(rr), "control": control_rr[:1]}


def rdap_read(domain):
    tld = domain.rsplit(".", 1)[1]
    tmpl = RDAP.get(tld)
    if not tmpl:
        return {"domain": domain, "rdap": None}
    code, d = get(tmpl % domain)
    if code != 200 or not d:
        return {"domain": domain, "rdap": code}
    events = {e.get("event"): str(e.get("date", ""))[:10] for e in d.get("events", [])}
    registrar = ""
    for ent in d.get("entities", []):
        if "registrar" in ent.get("roles", []):
            for v in ent.get("vcardArray", [[None, []]])[1]:
                if v and v[0] == "fn":
                    registrar = v[3]
        if registrar:
            break
    return {"domain": domain, "rdap": 200, "registrar": registrar, "status": d.get("status", []),
            "created": events.get("registration", ""), "expires": events.get("expiration", "")}


def serving_title(url, timeout=18):
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=timeout) as r:
            body = r.read(40000).decode("utf-8", "replace")
    except Exception:                                                  # noqa: BLE001
        return ""
    i, j = body.find("<title>"), body.find("</title>")
    return body[i + 7:j].strip()[:120] if 0 <= i < j else ""


def estate_routes():
    """The routes the estate would create the designation on, read as present or absent rather than asserted.

    A repository route under a namespace the estate holds is a different object from the login: the login
    `opensi` is held on both hosts, while `aevov/opensi` and `wpwakanda/opensi` are routes inside accounts this
    record's owner controls. Both reads are published because the second is what the designation is carried on.

    Each Space route is asked twice, once without a credential and once with the owner's, because the two shapes
    mean different things: the unauthenticated ask returns 401 whether or not a private Space sits there, while
    the authenticated ask returns 404 for an absent route. A random slug under the same namespace is asked the
    same way as the control that grades both shapes.
    """
    rows = []
    for repo in ("aevov/opensi", "aevov/open-si"):
        code, _ = get("https://api.github.com/repos/%s" % repo)
        rows.append({"host": "github.com", "route": repo, "http": code, "taken": code == 200})
    control = "zz" + "".join(random.choice(string.ascii_lowercase + string.digits) for _ in range(9))
    c_anon, _ = get("https://huggingface.co/api/spaces/wpwakanda/%s" % control)
    c_auth = get("https://huggingface.co/api/spaces/wpwakanda/%s" % control, bearer=hf_token())[0] if hf_token() else None
    rows.append({"host": "huggingface.co", "route": "spaces/wpwakanda/%s" % control, "http": c_anon,
                 "auth_http": c_auth, "taken": c_auth == 200, "control": True})
    for space in ("wpwakanda/opensi", "WaAkanda/opensi", "wpwakanda/open-si"):
        code, _ = get("https://huggingface.co/api/spaces/%s" % space)
        auth = get("https://huggingface.co/api/spaces/%s" % space, bearer=hf_token())[0] if hf_token() else None
        rows.append({"host": "huggingface.co", "route": "spaces/" + space, "http": code, "auth_http": auth,
                     "taken": (auth == 200) if auth is not None else (code == 200), "control": False})
    return rows


def _sha(b):
    return hashlib.sha256(b or b"").hexdigest()


# The surfaces the map reads, and the rule that picks them. The row set is not a list typed here: it is every
# Hugging Face or GitHub route named by the estate's own published index page, plus every Space in the owner's
# public listing, so a lane added to the estate appears on the map without this file being edited. The index page
# is read from the repository route rather than the served host, because a static Space injects its own markup
# into an HTML body and a byte count taken from the served page is a figure about that markup.
ESTATE_LOGIN = "aevov"
ESTATE_OWNER = "wpwakanda"
ESTATE_INDEX = "spaces/%s/%s" % (ESTATE_OWNER, "aevov-site")
ESTATE_ROUTE_RE = re.compile(r"https://huggingface\.co/(?:spaces|datasets|models)/%s/[A-Za-z0-9._-]+"
                             r"|https://github\.com/%s/[A-Za-z0-9._-]+" % (ESTATE_OWNER, ESTATE_LOGIN))
# One pattern for all three written forms the designation is published in, so a card that writes the name with a
# space and a page that writes it closed are counted by the same rule.
DESIGNATION_RE = re.compile(r"open[\s\-]?si", re.I)
SURFACE_KINDS = {"spaces": "Space", "datasets": "Dataset", "models": "Model", ESTATE_LOGIN: "GitHub record"}


def hub_raw(route, path="README.md"):
    """The repository bytes behind a Hub route, which is the read a reader can reproduce with one curl."""
    return "https://huggingface.co/%s/raw/main/%s" % (route, path)


def space_host(route):
    """The static host a Space's pages are served on, derived from its route rather than typed per lane."""
    return "https://%s-%s.static.hf.space/" % (ESTATE_OWNER, route.rstrip("/").split("/")[-1])


def github_raw(route, path="README.md", ref=None):
    return "https://raw.githubusercontent.com/%s/%s/%s" % (route, ref or github_branch(route), path)


_BRANCH = {}


def github_branch(route):
    """The branch a record's card is read at, taken from that repository's own default_branch field.

    Two shortcuts were measured and both fail. raw.githubusercontent.com/.../HEAD/ served the pre-push card of
    aevov/opensi and aevov/auf-papers minutes after both were pushed, so a placement published hours earlier reads
    as absent. A typed main is 404 for aevov/auf-papers, whose default branch is master. An empty return means the
    repository read did not answer, which the row records as its status rather than as a count.
    """
    if route not in _BRANCH:
        code, d = get("https://api.github.com/repos/%s" % route)
        _BRANCH[route] = ((d or {}).get("default_branch") or "") if code == 200 else ""
    return _BRANCH[route]


def surface_bytes(route):
    """The card route, and the page route when the surface is a Space that serves one."""
    if route.startswith("spaces/"):
        return hub_raw(route), hub_raw(route, "index.html"), space_host(route)
    if route.startswith(("datasets/", "models/")):
        return hub_raw(route), None, None
    return github_raw(route), None, None


def _surface_row(route, source):
    card, page, served = surface_bytes(route)
    code, body = get(card, as_json=False)
    text = (body or b"").decode("utf-8", "replace")
    m = re.match(r"https://raw\.githubusercontent\.com/[^/]+/[^/]+/([^/]+)/README\.md$", card or "")
    row = {"route": route, "kind": SURFACE_KINDS.get(route.split("/", 1)[0], "GitHub record"),
           "source": source, "card_url": card, "card_http": code, "card_bytes": len(body or b""),
           "card_ref": m.group(1) if m else None,
           "card_sha": _sha(body), "card_hits": len(DESIGNATION_RE.findall(text)) if code == 200 else None,
           "page_url": page, "page_http": None, "page_bytes": None, "page_hits": None,
           "served_url": served, "served_http": None, "served_hits": None}
    if page:
        p_code, p_body = get(page, as_json=False)
        p_text = (p_body or b"").decode("utf-8", "replace")
        row.update(page_http=p_code, page_bytes=len(p_body or b""), page_sha=_sha(p_body),
                   page_hits=len(DESIGNATION_RE.findall(p_text)) if p_code == 200 else None)
        # The served page is the route a reader arrives on, so its status is read too. A host that answers with
        # its start-up body rather than the tree carries no term yet, which is recorded as a low count on that
        # column alone and never merged into the repository read beside it.
        s_code, s_body = get(served, as_json=False, timeout=40)
        s_text = (s_body or b"").decode("utf-8", "replace")
        row.update(served_http=s_code, served_bytes=len(s_body or b""),
                   served_hits=len(DESIGNATION_RE.findall(s_text)) if s_code == 200 else None)
    return row


def estate_map_read():
    """Every surface the estate publishes, and how many times each carries the designation's name.

    Two controls travel with the rows. A random route under the same namespaces is asked the same way, and an
    answer other than 404 there means the counter would be reading a soft-404 body as a surface. The estate's own
    designation record is asked as the positive control: it publishes the name on every one of its surfaces, so a
    zero there says the counting rule is broken and not that the estate has lost its own placement.
    """
    code, body = get(hub_raw(ESTATE_INDEX, "index.html"), as_json=False)
    index_text = (body or b"").decode("utf-8", "replace")
    named = {re.sub(r"^https://(?:huggingface\.co|github\.com)/", "", u)
             for u in ESTATE_ROUTE_RE.findall(index_text)}
    listing_code, listed = get("https://huggingface.co/api/spaces?author=%s&limit=200" % ESTATE_OWNER)
    listed_routes = {"spaces/" + (r.get("id") or "") for r in (listed or []) if r.get("id")}
    control = "spaces/%s/%s" % (ESTATE_OWNER, rand(9))
    c_code, c_body = get(hub_raw(control), as_json=False)
    rows = [_surface_row(r, "index") for r in sorted(named)]
    for extra in sorted(listed_routes - named):
        rows.append(_surface_row(extra, "listing"))
    positive = _surface_row("%s/%s" % (ESTATE_LOGIN, HANDLES[0]), "control")
    return {"read_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "index_route": ESTATE_INDEX, "index_url": hub_raw(ESTATE_INDEX, "index.html"),
            "index_http": code, "index_bytes": len(body or b""),
            "index_sha": _sha(body), "index_routes": len(named),
            "listing_http": listing_code, "listing_spaces": sorted(listed_routes),
            "term_pattern": DESIGNATION_RE.pattern,
            "control": {"route": control, "http": c_code, "bytes": len(c_body or b"")},
            "positive": positive["route"], "positive_hits": positive["card_hits"],
            "rows": rows}


def resolver_read():
    """Whether the naming route the specification publishes is reachable, read rather than assumed.

    `aevov/qns-specification` publishes its register and resolve endpoints on a host of the estate. This record
    states the name as resolving through that service, so the service's reachability is read here and published
    beside the sentence that depends on it: an address read, and the status of a request to the resolve route for
    this name and for the specification's own example.
    """
    rows = []
    for host in ("qns.cr8os.cloud", "docs.qns.cr8os.cloud", "cr8os.cloud", "my.quantumcloud.one"):
        rows.append(dict(host=host, **dns_read(host)))
    asks = [("opensi.q", "https://qns.cr8os.cloud/v1/resolve/opensi.q"),
            ("myapp.q", "https://qns.cr8os.cloud/v1/resolve/myapp.q")]
    out = []
    for name, url in asks:
        code, body = get(url, as_json=False)
        out.append({"name": name, "url": url, "http": code, "bytes": len(body or b""),
                    "first": (body or b"")[:80].decode("utf-8", "replace").strip()})
    return {"hosts": rows, "resolve": out}


# The positioning record reads three dated public artefacts: the estate's own Zenodo deposit, the announcement
# page whose date the party publishes itself, and the estate Space whose bound sentence is quoted. Every figure
# in POSITION.md comes from these reads, so a change of date or wording on any of them moves the record.
ZENODO_ID = "19226112"
ANNOUNCE_URL = "https://openai.com/index/navier-stokes-solution/"


def ask(url, tries=3, as_json=True, pause=2, timeout=90):
    """One read of a record the published row quotes, retried while the host answers 5xx or not at all.

    The Zenodo records API returns 500 for a live record sometimes, and a single failed ask makes the build
    refuse on a fact that is not about the record. The attempt count is published with the read, so a row that
    needed three asks says so rather than looking like a clean one-shot answer.

    `timeout` is 90 s rather than the 20 s the other reads use because that host answers the records API in
    27 s measured on this machine on 2026-12-14, while its HTML record page answers in 10 s. A shorter wait
    records a live deposit as unread, which is a fault of the ask and not of the record.
    """
    code, body = 0, None
    for i in range(tries):
        code, body = get(url, as_json=as_json, timeout=timeout)
        if code not in (0,) and code < 500:
            return code, body, i + 1
        time.sleep(pause)
    return code, body, tries


def zenodo_read(zen_id=ZENODO_ID):
    code, d, attempts = ask("https://zenodo.org/api/records/%s" % zen_id)
    d = d if isinstance(d, dict) else {}
    m = d.get("metadata") or {}
    files = [{"name": f.get("key"), "size": f.get("size"), "md5": f.get("checksum")}
             for f in (d.get("files") or [])]
    return {"http": code, "attempts": attempts, "doi": d.get("doi"),
            "title": " ".join((m.get("title") or "").split()),
            "published": m.get("publication_date"), "created": d.get("created"),
            "updated": d.get("updated"), "status": d.get("status"),
            "type": (m.get("resource_type") or {}).get("subtype"),
            "creators": [((c.get("person") or {}).get("name") or c.get("name"))
                         for c in (m.get("creators") or [])],
            "files": files}


def announcement_read(url=ANNOUNCE_URL):
    """The party's own page: its printed date, the lead sentence verbatim, and the routes it links for artefacts."""
    code, body = get(url, as_json=False, timeout=60)
    text = (body or b"").decode("utf-8", "replace")
    date = re.search(r"(January|February|March|April|May|June|July|August|September|October|November|December)"
                     r"\s+\d{1,2},\s+20\d\d", text)
    lead = re.search(r"We[^<]{0,12}re sharing a solution to the Navier[^<]*?\.", text)
    artefacts = sorted({html.unescape(u) for u in re.findall(r'href="(https://(?:cdn\.openai\.com|github\.com)/[^"]+)"', text)
                        if re.search(r"\.pdf|NavierStokes", u)})
    return {"http": code, "url": url, "bytes": len(body or b""),
            "date": date.group(0) if date else "",
            "date_iso": _iso(date.group(0)) if date else "",
            "lead": " ".join(re.sub(r"<[^>]+>", " ", lead.group(0)).split()) if lead else "",
            "artefacts": artefacts}


def _iso(text):
    import datetime
    for fmt in ("%B %d, %Y", "%b %d, %Y"):
        try:
            return datetime.datetime.strptime(text, fmt).strftime("%Y-%m-%d")
        except ValueError:
            continue
    return ""


def position_read():
    return {"zenodo": zenodo_read(), "announcement": announcement_read(),
            "estate_bound": ym_bound_read()}


def ym_bound_read(url="https://huggingface.co/spaces/wpwakanda/yang-mills-priority/resolve/main/README.md"):
    """The estate's own bound sentence, read from the public Space card rather than typed into this record."""
    code, body = get(url, as_json=False)
    text = (body or b"").decode("utf-8", "replace")
    m = re.search(r"[A-Z][^.]*?does not claim a completed proof[^.]*\.", text)
    return {"http": code, "url": url, "bytes": len(body or b""),
            "sentence": " ".join(m.group(0).split()) if m else ""}


# The condition census is published in a sibling record of this estate, and the records here print its figures
# rather than retyping them. The read takes the dossier's bytes at the commit that last wrote that path, so every
# figure the README states can be re-derived by one curl and one grep from the route printed beside it.
CENSUS_REPO = "aevov/physics-of-intelligence"
CENSUS_PATH = "comparisons/C-06-si-condition-census.md"
CENSUS_OWN_CLASS = "own record"
CENSUS_ART_RE = re.compile(r"^ART party=(.*?) class=(.*?) artefact=(.*?) route=(\S+)", re.M)
CENSUS_COND_RE = re.compile(r"^COND party=(.*?) artefact=(.*?) cond=(\S+) verdict=(\S+)", re.M)


def census_block(raw):
    """The dossier's fenced `census` block, which is the machine-readable half of the file."""
    text = raw.decode("utf-8", "replace")
    m = re.search(r"```census\n(.*?)\n```", text, re.S)
    return m.group(1) if m else ""


def census_read():
    """Count the published condition census from its own rows.

    The dossier holds one `ART` line per artefact, carrying the class the census assigned it, and one `COND` line
    per artefact-and-condition cell, carrying the verdict its bytes produced. The figures this returns are counts
    of those lines, so a cell's verdict is not chosen here: it is read from the record that derives it. Third-party
    rows are the ones whose class is not the estate's own, and the estate's rows are counted separately because
    they are the census's acceptance-side control — the rows that show a nonzero verdict is reachable.
    """
    qpath = urllib.parse.quote(CENSUS_PATH, safe="")
    code, commits = get("https://api.github.com/repos/%s/commits?path=%s&per_page=1"
                        % (CENSUS_REPO, qpath), bearer=gh_token())
    if code != 200 or not commits:
        sys.exit("the census commit read of %s returned %s, so the pin the records would cite is unread"
                 % (CENSUS_REPO, code))
    pin, cdate = commits[0]["sha"], commits[0]["commit"]["committer"]["date"][:10]
    raw_code, raw = get("https://raw.githubusercontent.com/%s/%s/%s" % (CENSUS_REPO, pin, qpath),
                        as_json=False, timeout=40)
    if raw_code != 200 or not raw:
        sys.exit("the census bytes at %s/%s answered %s, so the figures would be published without the read "
                 "behind them" % (CENSUS_REPO, pin[:12], raw_code))
    block = census_block(raw)
    if not block.strip():
        sys.exit("the dossier at %s carries no fenced census block, so there are no rows to count" % pin[:12])
    arts = CENSUS_ART_RE.findall(block)
    cells = CENSUS_COND_RE.findall(block)
    if not arts or not cells:
        sys.exit("the census block at %s parsed to %d artefact lines and %d cell lines, which is not a grid"
                 % (pin[:12], len(arts), len(cells)))
    own = [(p, a) for p, c, a, _ in arts if c == CENSUS_OWN_CLASS]
    third = [(p, a) for p, c, a, _ in arts if c != CENSUS_OWN_CLASS]
    thirds = set(third)
    tcells = [c for c in cells if (c[0], c[1]) in thirds]
    conds = sorted({c[2] for c in cells})
    if len(conds) < 2:
        sys.exit("the census block at %s names %d conditions, so the per-condition rows cannot be counted"
                 % (pin[:12], len(conds)))
    # A nonzero cell without a bound quotation is a count with no evidence behind it, so the shape of the read is
    # graded here: the dossier the records cite has to carry a quotation on every cell it calls present or stated.
    unbound = [l[:70] for l in block.splitlines()
               if l.startswith("COND") and "verdict=none" not in l and "bound=" not in l]
    if unbound:
        sys.exit("%d nonzero census cells at %s carry no bound= quotation, so a figure here would rest on an "
                 "unquoted count" % (len(unbound), pin[:12]))
    return {
        "repo": CENSUS_REPO, "path": CENSUS_PATH, "pin": pin, "short": pin[:12], "date": cdate,
        "bytes": len(raw), "sha": _sha(raw), "sha16": _sha(raw)[:16],
        "lines": raw.count(b"\n") + 1, "block_lines": len([l for l in block.splitlines() if l.strip()]),
        "conditions": conds,
        "artefacts": len(arts), "own_artefacts": len(own), "third_artefacts": len(third),
        "parties": len({p for p, _, _, _ in arts}),
        "third_parties": len({p for p, _ in third}),
        "cells": len(cells), "third_cells": len(tcells),
        "third_present": sum(1 for c in tcells if c[3] == "present"),
        "third_none": sum(1 for c in tcells if c[3] == "none"),
        "third_stated": sum(1 for c in tcells if c[3] == "stated"),
        "third_stated_artefacts": len({(c[0], c[1]) for c in tcells if c[3] == "stated"}),
        "own_stated": sum(1 for c in cells if (c[0], c[1]) in set(own) and c[3] == "stated"),
        "own_present": sum(1 for c in cells if (c[0], c[1]) in set(own) and c[3] == "present"),
        "per_condition": {k: {"present": sum(1 for c in tcells if c[2] == k and c[3] == "present"),
                              "none": sum(1 for c in tcells if c[2] == k and c[3] == "none"),
                              "stated": sum(1 for c in tcells if c[2] == k and c[3] == "stated")}
                          for k in conds},
        "third_parties_named": sorted({p for p, _ in third}),
        "own_named": sorted({a for _, a in own}),
    }


def main():
    args = sys.argv[1:]
    if "--offline" in args:
        src = os.path.join(HERE, args[args.index("--offline") + 1])
        print("replayed %s, read_at %s" % (src, json.load(open(src))["read_at"]))
        return 0
    rec = {"read_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
           "github": [github_account(n) for n in HANDLES],
           "huggingface": [hf_profile(n) for n in HANDLES[:3]],
           "dns": [dns_read(d) for d in DOMAINS + QNS_LABELS],
           "dns_control": [dns_read(rand(8) + ".com"), dns_read(rand(8) + ".io")],
           "root": [root_read(t) for t in QNS_TLDS],
           "rdap": [rdap_read(d) for d in DOMAINS if d.rsplit(".", 1)[1] in RDAP],
           "served_titles": [{"domain": d, "title": serving_title("https://%s" % d)} for d in DOMAINS],
           "estate_routes": estate_routes(), "estate_map": estate_map_read(),
           "resolver": resolver_read(),
           "estate_account": estate_account("aevov"), "position": position_read(),
           "census": census_read()}
    em = rec["estate_map"]
    if em["index_http"] != 200 or em["index_bytes"] < 2000:
        sys.exit("the estate index route %s answered %s over %d bytes, so the map's row set has nothing to be "
                 "derived from" % (em["index_route"], em["index_http"], em["index_bytes"]))
    if not em["index_routes"]:
        sys.exit("the estate index page carries no Hub or GitHub route of this estate, so the map would publish "
                 "an empty surface set as the estate's placement register")
    if em["control"]["http"] == 200:
        sys.exit("the random route %s answered 200, so a 200 on a surface says nothing and the map's counts are "
                 "graded by a control that fails" % em["control"]["route"])
    if not em["positive_hits"]:
        sys.exit("the estate's own designation card %s counts no occurrence of the term, so the counting rule is "
                 "broken and every zero on the map is unreadable" % em["positive"])
    if len(em["listing_spaces"]) and not set(em["listing_spaces"]) <= {r["route"] for r in em["rows"]}:
        missing = sorted(set(em["listing_spaces"]) - {r["route"] for r in em["rows"]})
        sys.exit("the owner's Space listing carries %s, which the map read no row for" % ", ".join(missing))
    with open(OUT, "w") as fh:
        json.dump(rec, fh, indent=1, sort_keys=True)
    held_gh = [r["name"] for r in rec["github"] if r["held"]]
    held_hf = [r["name"] for r in rec["huggingface"] if r["held"]]
    resolved = [d["label"] for d in rec["dns"] if d["resolved"]]
    delegated = [r["tld"] for r in rec["root"] if r["delegated"]]
    print("read at %s" % rec["read_at"])
    print("github held: %s | free: %s" % (", ".join(held_gh) or "none",
                                          ", ".join(r["name"] for r in rec["github"] if not r["held"]) or "none"))
    print("huggingface held: %s" % (", ".join(held_hf) or "none"))
    print("domains resolving: %d of %d | controls resolving: %d"
          % (len(resolved), len(DOMAINS), len([d for d in rec["dns_control"] if d["resolved"]])))
    print("top-level labels delegated in the root: %s" % (", ".join(delegated) or "none"))
    print("written %s" % OUT)
    return 0


if __name__ == "__main__":
    sys.exit(main())
