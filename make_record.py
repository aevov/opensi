#!/usr/bin/env python3
"""Write the Open SI designation record from the reads this lane takes, so no figure in it is typed.

usage: python3 make_record.py

`README.md` is the designation: what the name is, what the abbreviation names in this estate's own published
use, the physical conditions the designation attaches to, and the bound on each claim. `NAME-INVENTORY.md` is
the dated holder table read by `inventory.py`: which GitHub logins, Hugging Face logins, domain labels and
top-level labels carry the string, and what each read returned.

Every number and digest in both files is re-read at build time from a pinned source: the name inventory's own
JSON, `aevov/thermics` CONDITIONS.md at its commit, the two Spatial Intelligence PDFs as `aevov/auf-papers`
manifests them, `aevov/qns-specification` README.md at its commit, and the published laws-of-sentience card. Each
of those three commits is the one that last wrote the cited file, read by `writer()` rather than taken as the
branch head, so a commit to some other file in that repository moves no citation here. Dates taken
from git are converted from the commit's epoch through `gmtime`, because this host's local day is eight hours
behind UTC and a short git date would print the previous day for a commit made after 16:00 Z.

An unfilled `@TOKEN@` in either template stops the build, as does an inventory read stamped before the
designation or older than `READ_FRESH_DAYS`, so a republish after a holder changes their account carries the new
state rather than restating the old.
"""
import collections
import datetime
import hashlib
import unicodedata

VS = set([0xFE00, 0xFE0F, 0x200D])
import json
import os
import re
import subprocess
import sys
import textwrap
import time

HERE = os.path.dirname(os.path.abspath(__file__))
SCRATCH = os.environ.get("OPENSI_SCRATCH") or os.path.dirname(HERE)
INV = os.path.join(HERE, "name-inventory.json")

AUTHOR = "Babatope Afolabi"
ORG = "WPWakanda LLC d/b/a Aevov Corporation"
GH_USER = "https://github.com/aevov"
NAME = "Open SI"
HANDLE = "opensi"
DESIGNATED_ISO = "2026-12-14"
DESIGNATED_LONG = "14 December 2026"
# The designation day is frozen: the owner directed the name on 14 December 2026, and every surface in the estate
# prints that day, so a later build cannot move it. The reads behind the holder table and the placement register are
# not frozen: they describe the name system on the day `inventory.py` ran, and the estate publishes across several
# days. `main()` therefore bounds a read by two separate tests rather than by equality with the designation day: a
# read stamped before the designation cannot describe it, and a read older than this window would be republished as
# a current count. `check_opensi.py` grades both bounds at their edges.
READ_FRESH_DAYS = 1
REPO_ID = "aevov/opensi"
SPACE_ID = "wpwakanda/opensi"
SPACE_HOST = "https://wpwakanda-opensi.static.hf.space"


def read_age(label, stamp, today):
    """Refuse a read that predates the designation or is older than the window this record publishes on.

    The two dates play different roles, so one equality test cannot grade both. `DESIGNATED_ISO` is the day the
    owner directed the name: it is a published fact and no later build moves it. A read stamp moves with every run
    of `inventory.py`, because the holder table and the placement register describe the name system on the day the
    instrument asked. This function therefore refuses a read from before the designation, a read stamped after this
    build, and a read older than `READ_FRESH_DAYS`, and `check_opensi.py` fires a row at each of those three.
    """
    day = stamp[:10]
    if day < DESIGNATED_ISO:
        sys.exit("the %s was read %s, before the designation date %s, so its rows would describe the name system "
                 "as it stood before the name was directed" % (label, day, DESIGNATED_ISO))
    if day > today:
        sys.exit("the %s is stamped %s, later than this build's UTC date %s, so no run of inventory.py on this "
                 "machine wrote it" % (label, day, today))
    age = (datetime.date.fromisoformat(today) - datetime.date.fromisoformat(day)).days
    if age > READ_FRESH_DAYS:
        sys.exit("the %s was read %s, %d day%s before this build on %s, past the %d-day window: re-run "
                 "inventory.py so the published rows describe the name system at this build rather than at that "
                 "read" % (label, day, age, "" if age == 1 else "s", today, READ_FRESH_DAYS))
    return age


def git(repo_dir, *args):
    return subprocess.run(["git", "-C", repo_dir] + list(args), capture_output=True, check=True).stdout


def day(epoch_text):
    return time.strftime("%Y-%m-%d", time.gmtime(int(epoch_text)))


HEX40 = re.compile(r"[0-9a-f]{40}")


def writer(repo_dir, path):
    """The commit that last wrote one file, which is the commit a route to that file has to name.

    The branch head is not that commit. A later commit touching another file leaves this file's bytes where they
    are while moving the head, so a head-derived route names a commit that never wrote the file it cites. Every
    figure the record prints beside the route (bytes, digest, a line number) reads the same at both commits, so
    only a file-scoped read can see the difference. `check_opensi.py` asks the same commit through
    `git rev-list -1 HEAD -- <path>`, a different command, and refuses a published route whose commit is neither
    that writer nor the head at a stamp the record itself states.
    """
    w = git(repo_dir, "log", "-1", "--format=%H", "HEAD", "--", path).decode().strip()
    if not HEX40.fullmatch(w):
        sys.exit("git -C %s log -1 --format=%%H HEAD -- %s printed %r, so this record would publish a route to %s "
                 "with no commit behind it" % (repo_dir, path, w[:40], path))
    return w


def commit_day(repo_dir, commit):
    """One commit's UTC day, taken from that object rather than from the end of a branch walk."""
    return day(git(repo_dir, "show", "-s", "--format=%ct", commit).decode().strip())


def blob(repo_dir, pin, path):
    raw = subprocess.run(["git", "-C", repo_dir, "show", "%s:%s" % (pin, path)],
                         capture_output=True, check=True).stdout
    return hashlib.sha256(raw).hexdigest(), len(raw), raw.decode("utf-8", "replace")


def status_phrase(match):
    """The record's own status clause for one condition: the printed paragraph to its first stop, less citations."""
    text = " ".join(part.strip() for part in match.group(1).splitlines() if part.strip())
    text = re.split(r"[.;]", text, maxsplit=1)[0]
    return " ".join(re.sub(r"\([^)]*\)", "", text).split())


def read_thermics():
    """The conditions register, counted from the record that publishes them rather than restated."""
    d = os.path.join(SCRATCH, "thermics-repo")
    pin = writer(d, "CONDITIONS.md")
    sha, size, text = blob(d, pin, "CONDITIONS.md")
    definitional = re.findall(r"^### (C-\d) (.+)$", text, re.M)
    # Each definitional block prints its own status line, so the status published beside a condition is the one
    # in that block rather than a word chosen here. A block without a Status line stops the build below.
    statuses = {}
    for block in re.split(r"^### ", text, flags=re.M)[1:]:
        head = re.match(r"(C-\d) ", block)
        if head:
            st = re.search(r"^Status\.\s+(.*?)(?:\n *\n|\Z)", block, re.M | re.S)
            statuses[head.group(1)] = status_phrase(st) if st else ""
    relational = re.findall(r"^\| (SEC-\d) \| (.+?) \| .*\| (.+?) \|$", text, re.M)
    not_graded = len(re.findall(r"declared, not graded", text))
    bands = re.search(r"sentience at ([0-9.]+) ≤ R < ([0-9.]+) and sapience at\s*\n?R ≥ ([0-9.]+)", text)
    anchors = len(re.findall(r"^\|\s*\[[^\]]+\]\(http", text, re.M))
    return {"pin": pin, "short": pin[:12], "date": commit_day(d, pin), "sha": sha, "bytes": size,
            "definitional": [{"id": i, "title": t.strip(), "status": statuses.get(i, "")}
                             for i, t in definitional],
            "relational": [{"id": i, "title": t.strip(), "status": s.strip()} for i, t, s in relational],
            "conditions": len(definitional) + len(relational), "not_graded": not_graded,
            "sentience": bands.group(1) if bands else "", "sentience_hi": bands.group(2) if bands else "",
            "sapience": bands.group(3) if bands else "", "anchor_rows": anchors}


def read_papers():
    """The two PDFs that publish the definition this designation uses, as the bundle's own manifest rows state them.

    The route pin is the commit that last wrote the two PDFs, since those blobs are what `git show` and
    `pdftotext` read. It is not derived from `ROOT-PDF-MANIFEST.md`: that file carries a citation of this record,
    so every estate re-pin rewrites it and moves its own writer commit, and a route named after it would be stale
    at the commit that made it stale. The manifest is still where the byte counts and digests come from, read at
    its own writer commit, and that commit is not printed anywhere in the record.
    """
    d = os.path.join(SCRATCH, "auf-papers")
    want = ["Embodied_Thermodynamic_Organism.pdf", "LBM_Definition_Declaration.pdf"]
    wrote = [(p, writer(d, p)) for p in want]
    if len({w for _, w in wrote}) != 1:
        sys.exit("%s, so one `@PAPERPIN@` cannot route both PDFs and the record would publish one commit for two "
                 "reads" % ", ".join("%s was written by %s" % (p, w[:7]) for p, w in wrote))
    pin = wrote[0][1]
    mpin = writer(d, "ROOT-PDF-MANIFEST.md")
    sha, size, text = blob(d, mpin, "ROOT-PDF-MANIFEST.md")
    rows = {}
    for line in text.splitlines():
        m = re.match(r"^\| \[([^\]]+\.pdf)\]\([^)]+\) \| ([\d,]+) \| `([0-9a-f]{64})` \|.*?\| "
                     r"`([0-9a-f]{7})` (\d{4}-\d{2}-\d{2}) \|", line)
        if m:
            rows[m.group(1)] = {"path": m.group(1), "bytes": m.group(2), "sha": m.group(3),
                                "commit": m.group(4), "date": m.group(5)}
    missing = [w for w in want if w not in rows]
    if missing:
        sys.exit("the papers manifest read at %s carries no row for %s, so the definition has no published "
                 "anchor to cite" % (mpin[:7], ", ".join(missing)))
    off = [w for w in want if rows[w]["commit"] != pin[:7]]
    if off:
        sys.exit("%s, so the route this record publishes would name a commit other than the one the bundle's own "
                 "manifest row states for that PDF" % ", ".join(
                     "%s is routed at %s while its manifest row states %s" % (w, pin[:7], rows[w]["commit"])
                     for w in off))
    # The definition sentences and the papers' own bound are quoted from the PDF bytes at the pinned commit,
    # read through pdftotext, so a wording change in the paper moves the record or stops the build.
    t1 = " ".join(pdf_text(d, pin, want[0]).split())
    t2 = " ".join(pdf_text(d, pin, want[1]).split())
    sec = re.search(r"((?:\d+(?:\.\d+)*)\s+)?Spatial Intelligence as Robotic Requirement", t1)
    d1 = re.search(r"The thermodynamic organism requires what we define as Spatial Intelligence:?(.*?)\.\s", t1)
    d2 = re.search(r"(Spatial Intelligence in the AUF framework is the capacity.*?generates)(?::(.*?)— unified)?", t2)
    bound = re.search(r"Spatial Intelligence as defined here is a theoretical requirement.*?as described\.", t1)
    for name, got in (("section heading", sec), ("first definition sentence", d1),
                      ("second definition sentence", d2), ("the papers' own bound", bound)):
        if not got:
            sys.exit("pdftotext over %s at %s returns no %s, so the record would quote a sentence it has not "
                     "read" % (want[0], pin[:7], name))
    rows[want[0]].update({"section": clean(sec.group(0)), "defn": clean(d1.group(1)),
                          "bound": clean(bound.group(0))})
    rows[want[1]].update({"defn": clean(d2.group(1)), "layers": clean(d2.group(2))})
    if not rows[want[1]]["layers"]:
        sys.exit("pdftotext over %s at %s gives no layer list after the definition, so the record would name "
                 "four fields it has not read" % (want[1], pin[:7]))
    return {"pin": pin, "sha": sha, "manifest_rows": len(rows), "pdfs": [rows[w] for w in want]}


def clean(text):
    """A quoted span as markdown prose: the PDF's symbol glyphs are dropped, whitespace is flattened."""
    text = re.sub(r"\([^)]*\)", "", text or "")
    text = "".join(c for c in text if unicodedata.category(c) != "So" and ord(c) not in VS)
    return re.sub(r"\s+([,.;:])", r"\1", " ".join(text.split())).strip()


def pdf_text(repo_dir, pin, path):
    raw = subprocess.run(["git", "-C", repo_dir, "show", "%s:%s" % (pin, path)],
                         capture_output=True, check=True).stdout
    return subprocess.run(["pdftotext", "-layout", "-", "-"], input=raw,
                          capture_output=True, check=True).stdout.decode("utf-8", "replace")


def read_qns():
    d = os.path.join(SCRATCH, "qns-specification")
    pin = writer(d, "README.md")
    root_ts = git(d, "log", "--reverse", "--format=%ct", pin).decode().splitlines()[0]
    sha, size, text = blob(d, pin, "README.md")
    lines = text.splitlines()
    find = lambda rx: next((i + 1 for i, l in enumerate(lines) if re.search(rx, l)), 0)
    out = {"pin": pin, "short": pin[:7], "date": commit_day(d, pin),
           "first": day(root_ts), "sha": sha, "bytes": size, "commits": int(git(d, "rev-list", "--count",
                                                                                pin).decode().strip()),
           "register_line": find(r"qns\.cr8os\.cloud/v1/register"),
           "resolve_line": find(r"qns\.cr8os\.cloud/v1/resolve"),
           "extension_line": find(r"Available for Chrome"),
           "docs_line": find(r"docs\.qns\.cr8os\.cloud"),
           "updated_line": find(r"my\.quantumcloud\.one")}
    unlocated = [k for k, v in out.items() if k.endswith("_line") and not v]
    if unlocated:
        sys.exit("the QNS specification read at %s carries no line matching %s, so a route would be cited with "
                 "a line number this build did not find" % (pin[:7], ", ".join(unlocated)))
    return out


def read_laws():
    """The published card of the laws Space, fetched from the Space rather than read from the local lane."""
    import urllib.request
    url = "https://huggingface.co/spaces/wpwakanda/laws-of-sentience/resolve/main/README.md"
    try:
        raw = urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "aevov-estate"}),
                                     timeout=30).read()
    except Exception as exc:                                           # noqa: BLE001
        sys.exit("the laws card could not be read at %s (%s); the six statements are cited by count, so the "
                 "count must come from the published card" % (url, exc))
    text = raw.decode("utf-8", "replace")
    rows = re.findall(r"^\| (\d) \| ([^|]+) \|", text, re.M)
    return {"url": url, "bytes": len(raw), "sha": hashlib.sha256(raw).hexdigest(), "laws": len(rows),
            "titles": [t.strip() for _, t in rows]}


def holders(inv):
    """The holder table, as the inventory's own rows state it, plus the estate routes read beside them."""
    gh = {r["name"]: r for r in inv["github"]}
    hf = {r["name"]: r for r in inv["huggingface"]}
    dns = {r["label"]: r for r in inv["dns"]}
    rdap = {r["domain"]: r for r in inv["rdap"]}
    root = {r["tld"]: r for r in inv["root"]}
    held = [n for n, r in gh.items() if r["held"]]
    free = [n for n, r in gh.items() if not r["held"]]
    return {"gh": gh, "hf": hf, "dns": dns, "rdap": rdap, "root": root, "held": held, "free": free,
            "hf_held": [n for n, r in hf.items() if r["held"]],
            "routes": inv["estate_routes"],
            "estate_free": [r["route"] for r in inv["estate_routes"]
                            if not r.get("control") and not r["taken"]],
            "resolving": [d for d, r in dns.items() if r["resolved"] and "." in d and not d.endswith(".q")],
            "unresolving": [d for d, r in dns.items() if not r["resolved"]],
            "controls_resolving": [d["label"] for d in inv["dns_control"] if d["resolved"]],
            "delegated": [t for t, r in root.items() if r["delegated"]],
            "not_delegated": [t for t, r in root.items() if not r["delegated"]]}


def space_rows(routes):
    """The Space-route reads, excluding the GitHub repository routes and the random-slug control."""
    return [r for r in routes if r["host"] != "github.com" and not r.get("control")]


def route_phrase(routes):
    """The Space-route reads as published text, derived from the two asks rather than typed.

    Returns the per-route phrase, the unauthenticated shape, the authenticated shape, the control's phrase, and the
    phrase naming what the estate's own Space route answers. The build stops when the authenticated ask is missing,
    because without it the record would be stating that a route is free on the strength of a response the Hub also
    gives for a private Space.
    """
    spaces = space_rows(routes)
    control = [r for r in routes if r.get("control")]
    if not spaces or not control:
        sys.exit("the route inventory carries no Space rows or no control row, so the phrase naming which routes "
                 "this designation is placed on has nothing to be derived from")
    missing = [r["route"] for r in spaces + control if r.get("auth_http") in (None, 0, "")]
    if missing:
        sys.exit("no authenticated read for %s, and an unauthenticated 401 does not distinguish a free route "
                 "from a private Space, so the record cannot state either way" % ", ".join(missing))
    held = [r for r in spaces if r["auth_http"] == 200]
    absent = [r for r in spaces if r["auth_http"] != 200]
    if not absent:
        sys.exit("every Space route answers 200 to the authenticated ask, so the record's sentence on the two "
                 "shapes has no absent route to describe and would print empty response-code sets")
    anon = sorted({str(r["http"]) for r in absent})
    auth = sorted({str(r["auth_http"]) for r in absent})
    own = "spaces/" + SPACE_ID
    # A 200 to the authenticated ask is the read that says an object is being served. That is correct for the
    # estate's own Space and is a false placement claim for anybody else's, so the two are separated here rather
    # than collapsed into one "not free" refusal: the record publishes what the route it routes to answers.
    foreign = [r["route"] for r in held if r["route"] != own]
    if foreign:
        sys.exit("%s answers 200 to the authenticated ask and is not %s, so the record would publish a placement "
                 "on a route this estate does not control" % (", ".join(foreign), own))
    if control[0]["auth_http"] == 200:
        sys.exit("the random slug answered 200 to the authenticated ask, so that read separates nothing and the "
                 "route rows would rest on a control that fails")
    o = [r for r in spaces if r["route"] == own]
    if not o:
        sys.exit("the route inventory carries no read for %s, so the record has nothing to state about the route "
                 "its own pages would be served on" % own)
    if o[0]["auth_http"] == 200:
        placed = "%s answers %s unauthenticated and %s authenticated, and serves the pages this record routes to" % (
            own, o[0]["http"], o[0]["auth_http"])
    else:
        placed = ("%s answers %s unauthenticated and %s authenticated, which is the shape a route with no object "
                  "behind it answers, so no page is served there on this read" % (own, o[0]["http"], o[0]["auth_http"]))
    phrase = ", ".join("%s asked without a credential %s, with the owner's %s"
                       % (r["route"], r["http"], r["auth_http"]) for r in spaces)
    ctrl = "%s answered %s unauthenticated and %s authenticated" % (
        control[0]["route"], control[0]["http"], control[0]["auth_http"])
    return phrase, " or ".join(anon), " or ".join(auth), ctrl, placed


README = """# Open SI

@NAME@ is the platform designation of this estate. Aevov names the products built here; Open SI names the
platform they sit on, and the abbreviation it carries is defined in this estate's own published papers, quoted
below. The designation was directed by the owner on @LONG@ and is recorded in [DESIGNATION.md](DESIGNATION.md).

The sentence this platform is built on is short: a system that reasons on a quantum-native substrate, in a
name space that substrate resolves, against conditions that are stated before any capability is claimed.

## What the abbreviation names here

SI is used here in the sense the estate's own papers define, not in the general sense of a system's
intelligence. The definition is published in two places inside `aevov/auf-papers`, read at commit
`@PAPERPIN@`:

| Paper | Definition | Bytes at the bundle's manifest row | SHA-256 | Manifested in |
|---|---|---|---|---|
| [Embodied_Thermodynamic_Organism.pdf](https://github.com/aevov/auf-papers/blob/@PAPERPIN@/@P1PATH@) | @P1SEC@: @P1DEFN@ | @P1BYTES@ | `@P1SHA@` | `@P1COMMIT@` @P1DATE@ |
| [LBM_Definition_Declaration.pdf](https://github.com/aevov/auf-papers/blob/@PAPERPIN@/@P2PATH@) | @P2DEFN@, stated for @P2LAYERS@ | @P2BYTES@ | `@P2SHA@` | `@P2COMMIT@` @P2DATE@ |

The papers carry their own bound, and it is reproduced here as the PDF reads: "@PBOUND@"

Open SI is therefore an open platform for that class of system, and the designation says what a substrate has
to satisfy before the phrase is used of it. It is not a claim that the phrase belongs to this estate. The
holders of the same string on other hosts are listed with their reads in [NAME-INVENTORY.md](NAME-INVENTORY.md).

## The conditions the designation attaches to

The physical conditions are published as their own record at [aevov/thermics](https://github.com/aevov/thermics),
read at commit `@THEMPIN@` (@THEMDATE@), in `CONDITIONS.md`, whose bytes at that commit hash to
sha256 prefix `@THEMSHA@` over @THEMBYTES@. That record states @CONDS@ conditions in two groups:

| Condition | As the record titles it | Status that record prints |
|---|---|---|
@CONDROWS@

@NOTGRADED@ of those conditions are labelled `declared, not graded` in that record's own status column, and
@DECLARED@ of the definitional group are labelled `declared`. The
bands it publishes put sentience at @SENT@ ≤ R < @SENTHI@ and sapience at R ≥ @SAPI@, and the governance
statements those bands come from are published as six sentences at
[spaces/wpwakanda/laws-of-sentience](https://huggingface.co/spaces/wpwakanda/laws-of-sentience), read as
@LAWSBYTES@ bytes hashing to the sha256 prefix `@LAWSSHA@`.

The consequence for a name is the reason this repository exists. A designation that runs on physical
conditions is either satisfied by a substrate or it is not, and the record says which of its conditions have
been graded. That is a definition with a status on every row. It is not an enforceable exclusion: anyone may
use the words "open" and "SI" in marketing, in a product name, or in a political statement, and this estate's
own register records the holders of this exact string on GitHub, on Hugging Face and in the domain system
instead of contesting them.

## The conditions counted across published systems

The class is a comparative claim, and this estate publishes it as a count taken from a sibling record. That
record is the condition census, published at

[comparisons/C-06-si-condition-census.md](https://github.com/@CENREPO@/blob/@CENPIN@/@CENPATH@)

and read at commit `@CENPIN@` (@CENDATE@) as @CENBYTES@ bytes hashing to sha256 prefix `@CENSHA@`. Its fenced
`census` block is @CENBLOCK@ machine-readable rows: one `ART` line per artefact, one `COND` line per artefact and
condition, and one `SUMMARY` line carrying the totals, so every figure below is a count of those lines rather than
a sentence about them.

@CENTHART@ third-party artefacts over @CENTHPARTIES@ named parties are graded on @CENTHCELLS@ cells, and
@CENTHSTATED@ of them state a condition as a property of the system the artefact describes. @CENTHPRESENT@ cells
are graded `present`, where the matched term is doing some other work in the sentence, and @CENTHNONE@ are graded
`none`. The @CENOWNSTATED@ `stated` cells in that grid belong to this estate's own `CONDITIONS.md`, graded by the
same read. The estate's artefacts are placed inside the census so that a result of all zeros is distinguishable
from an instrument that cannot return a nonzero verdict.

Counted per condition over the same cells: @CENDIST@.

| Condition | stating it of the system described | term doing other work | term absent |
|---|---|---|---|
@CENROWS@

The bounds travel with that count as the dossier publishes them, in its section 9, rather than as additions
made here. It grades published descriptions rather than machines: a `none` cell says the artefact does not state
the condition, which that section reads as the only thing a reader of a page can check. Its population is the
@CENTHART@ artefacts its section 3 lists, not every system in the field. It claims no ranking of any party, and
it accepts no capability figure, benchmark score or parameter count from the material it reads.

What the count supports is a statement about requirements. The @CONDS@ conditions describe a substrate whose
geometry, coherence variable, energy budget and thermal load are properties of the machine's own state, with the
relational group read as a mirror relation at substrate level, a topological fixed point, a biological coupling
lane and a hardware primitive. A system built to satisfy them needs a quantum, resonance and sentience native
environment, and @CENTHSTATED@ of the @CENTHART@ third-party artefacts read above state any of the @CONDS@ as a
property of what they describe. This estate's own surfaces for that class are published on the naming layer the
next section reads: @QNSFREE@, resolved through Quantum Name Service rather than through a conventional browser.

## Where the name resolves

`opensi` is not held by this estate as a registered domain, and it is not held here as a login on either
host where a platform account would normally sit: `github.com/opensi` and `huggingface.co/OpenSI` belong to
other accounts, as the inventory records with the date of each read. The name this estate publishes it under
resolves through Quantum Name Service, the naming layer specified in
[aevov/qns-specification](https://github.com/aevov/qns-specification) at commit `@QNSPIN@` (@QNSDATE@,
@QNSCOMMITS@ commits since @QNSFIRST@):

- `opensi.q` and `opensi.quantum` are the QNS forms of the name. The specification publishes its register and
  resolve routes at `README.md:@QNSREG@` and `README.md:@QNSRES@`, read at the commit above.
- A conventional browser does not perform that resolution. The specification states at `README.md:@QNSEXT@`
  that transparent `.q` resolution is provided by the estate's extension for Chrome, Firefox, Edge and Brave,
  or by the native browser, which places the lookup inside this estate's software stack rather than in a
  browser's own resolver path.
- The reachability of that service is read rather than assumed. On this build the host of the published routes,
  `qns.cr8os.cloud`, returned @RESADDR@ and an ask of the resolve route for `opensi.q` gave @RESEQ@, so this
  record states the naming route as specified and not as verified live. `check_opensi.py` re-runs the ask, and a
  build on which the resolver answers publishes the answer in place of this sentence.
- The top-level labels themselves carry no delegation in the DNS root, which is the read that limits the
  claim: the inventory asks the root servers for `quantum.` and `q.` and records what comes back, beside the
  same read for `com.` and `ai.` as controls.

The naming layer and the substrate class are published as two records that say different things: the
specification defines how a name is resolved, and the thermics record defines what a substrate has to satisfy.
Neither is an argument about a third party's use of a word.

## Surfaces carrying the designation

| Surface | Route | What it carries |
|---|---|---|
| This repository | [@REPO@](https://github.com/@REPO@) | The designation, the holder inventory, the positioning, the read register and the condition summary |
| The Space | [@SPACE@](https://huggingface.co/spaces/@SPACE@) | The published pages: the designation, the conditions, the naming route and the records map |
| Pages | [@HOST@](@HOST@/) | The same record as a served page set |
| The conditions record | [aevov/thermics](https://github.com/aevov/thermics) | The @CONDS@ conditions, with the status of each |
| The naming layer | [aevov/qns-specification](https://github.com/aevov/qns-specification) | The `.q` and `.quantum` resolution protocol |
| The definition's source papers | [aevov/auf-papers](https://github.com/aevov/auf-papers) | The two PDFs quoted above, with their manifest digests |
| The placement register | [ESTATE-MAP.md](ESTATE-MAP.md) | The @MAPSURFACES@ surfaces this estate publishes, @MAPCARRYS@ of them carrying the name at the read of @MAPREAD@ |

## What this record does not claim

- No priority over the string. It is read today as @GHORGS@, as @HFHOLDER@, and as a label that answers on the
  open web at @DOMS@ of @DOMTOTAL@ conventional registrations tried, which is the read that contradicts any
  claim that the string is absent from the domain system. @SERVED@ of them answer with a page title rather than
  an address alone, and the @NQUOTED@ quoted below are the ones whose titles state what another party uses the
  abbreviation for: `opensi.net` titled "@INSTITUTE@" and `opensi.dev` titled "@DEVCLAIM@". @SALE@ is read as a
  sale listing. The same read gives @QNSFREE@ no address, which is what the root-delegation row of the
  inventory records. The reads, their date and the controls that bound them are in
  [NAME-INVENTORY.md](NAME-INVENTORY.md).
- No comparison with any organisation's capability. Where a third party is named in this estate's dated
  register, the comparison is about the artefact and the dates, not about the organisation. The dated
  artefacts the positioning rests on, and the bound each side states, are in [POSITION.md](POSITION.md).
- No graded result belonging to another record. The status column quoted above is the thermics record's own,
  including its @NOTGRADED@ rows that it states it has not graded.
- No endorsement by anyone. Nothing in this repository is presented as the position of a third party.

## What is in this repository

| Path | Written by | What it carries |
|---|---|---|
| `README.md` | `make_record.py` | The designation's own summary: the class, the conditions, the census of those conditions across published systems, the naming route, the surfaces |
| `NAME-INVENTORY.md` | `make_record.py` | The holder register: GitHub, Hugging Face, domain, RDAP, served title, root delegation |
| `POSITION.md` | `make_record.py` | The positioning sentence and the two dated artefacts it rests on |
| `ESTATE-MAP.md` | `make_record.py` | The placement register: every surface this estate publishes, with the count of the name on each card and page, and the read date |
| `STATUS.md` | `make_record.py` | The read register: which instrument produced each figure, and at what moment |
| `DESIGNATION.md` | not regenerated | The direction the owner gave, the three reasons no account rename was performed, the census read the summary above cites, and the limits of what a definition asserts |
| `name-inventory.json` | `inventory.py` | The raw reads every record above is derived from |
| `inventory.py` | not regenerated | The instrument that takes the reads and writes the inventory |
| `make_record.py` | not regenerated | The generator that turns the inventory into the four records |
| `check_opensi.py` | not regenerated | The gate: rebuilds the records, re-derives the anchors, and grades its own refusals |
| `LICENSE` | not regenerated | Three classes of material, and the terms on each |
| `CITATION.bib` | not regenerated | The entry to cite, with the deposit DOI |

`python3 check_opensi.py` rebuilds the four generated files in a temporary tree, requires the rebuild to be
byte-identical to what is committed, re-derives each dated figure from its own source, and edits the inventory
in memory to show the build refuses a wrong read. `--live` additionally re-runs `inventory.py` and reports which
rows moved.

Recorded by @AUTHOR@, @ORG@. Designated @LONG@. The holder reads in the inventory were taken @READAT@.
"""

INVENTORY = """# Who holds the string opensi, and what this estate holds

Every row is the shape of a read, not a judgement about entitlement. The reads were taken
@READAT@ by `inventory.py`, which is committed here so a later reader re-runs them instead of trusting this
file. Each class of read is published with the control that would falsify it: a random sibling asked the same
way at the same moment, and a top-level label that is known to be delegated.

## GitHub logins

| Login | Held | Account | Type | Created | Public repos | What the account is |
|---|---|---|---|---|---|---|
@GHROWS@

`github.com/opensi` is an @GHOPENSITYPE@ created @GHOPENSICREATED@ whose repositories were last pushed
@GHOPENSIPUSHED@: @GHOPENSIREPOS@. The estate's GitHub surface is `@ACCLG@`, a @ACCTYPE@ account created
@ACCREATED@ whose display name carries the abbreviation ("@ACCDISPLAY@"). The repository routes the estate
would use were read at the same moment: @GHROUTES@.

## Hugging Face logins

| Login | Profile route | Redirects to | Models | Datasets | Spaces | Held |
|---|---|---|---|---|---|---|
@HFROWS@

The control ask was a random profile path at the same moment and returned @HFCTRL@, which is what a free login
returns. `huggingface.co/OpenSI` serves @HFMODELS@ model repositories, named @HFMODELNAMES@. The Space routes
this estate names returned @HFSPACEROUTES@. @HFPLACED@. The two asks are read together because they mean different
things about a route that serves nothing: asked without a credential the Hub answers @HFANON@ for a route with no
public object and for a private Space alike, so that read alone cannot say a route is free, while asked with the
owner's credential the same route answers @HFAUTH@, which is what a route with no object behind it answers. The
control ask used a random slug under the same namespace: @HFCTRLROUTE@, so the authenticated read distinguishes the
two shapes rather than reporting a permission error for every route. A route this designation is not published on
is therefore read as absent from its authenticated 404, not inferred from a refusal.

## Domain labels

| Label | Addresses returned | Registrar read | Registration status | Page title served |
|---|---|---|---|---|
@DNSROWS@

Two random sibling labels asked the same way at the same moment returned @CTRLS@, so the answers above are not
a wildcard. @DNSCOUNT@ of @DNSTOTAL@ `opensi` labels carrying a conventional top-level resolve to an address,
which is the read that
contradicts the sentence "opensi does not exist on the internet as a domain name". What is true, and what the
platform's own page states, is narrower: this estate does not hold any of those labels, and its route for the
name is QNS, which a conventional browser does not resolve.

## Top-level labels, and the limit that places on the naming claim

| Label | Name servers returned | Delegated in the DNS root | Control read |
|---|---|---|---|
@ROOTROWS@

`.quantum` and `.q` carry no delegation in the root, so the absence of `opensi.quantum` from the domain system
is a property of those top-level labels and not of the string `opensi`. `com` and `ai` are read beside them as
positive controls and do return root name servers. Any published sentence of the form "the name does not exist
as a domain" must state which system it is absent from; the page at
[spaces/@SPACE@](https://huggingface.co/spaces/@SPACE@) states QNS, and this table is the read behind it.

## The naming service this designation routes through

| Host | Addresses returned | Where the specification uses it |
|---|---|---|
@RESROWS@

| Ask | Route | Result of the ask |
|---|---|---|
@RESASKS@

The specification publishes the register route at `README.md:@QNSREG@` and the resolve route at
`README.md:@QNSRES@` of commit `@QNSPIN@`, read on the date above. @RESSUM@

## Re-running the reads

```
python3 inventory.py
python3 make_record.py
python3 check_opensi.py
```

`check_opensi.py` re-derives every row above from a fresh inventory and refuses the build when the published
file and the read disagree, and it grades its own refusal by editing the inventory in memory.
"""


def months_between(later, earlier):
    """How far the announcement date sits after the deposit date, counted in whole months and remaining days."""
    import calendar
    import datetime
    a = datetime.date.fromisoformat(later)
    b = datetime.date.fromisoformat(earlier)
    if a < b:
        return "before it, by " + months_between(b, a)

    def add(d, n):
        y = d.year + (d.month - 1 + n) // 12
        m = (d.month - 1 + n) % 12 + 1
        return datetime.date(y, m, min(d.day, calendar.monthrange(y, m)[1]))

    months = (a.year - b.year) * 12 + (a.month - b.month)
    if add(b, months) > a:
        months -= 1
    days = (a - add(b, months)).days
    return "%d %s and %d days" % (months, "month" if months == 1 else "months", days)


def fill(text, mapping):
    blank = sorted(k for k, v in mapping.items() if not str(v).strip())
    if blank:
        sys.exit("tokens mapped to an empty read: %s, so the record would print a sentence with a hole in it"
                 % ", ".join(blank))
    for k, v in mapping.items():
        text = text.replace("@%s@" % k, str(v))
    left = sorted(set(re.findall(r"@[A-Z0-9]+@", text)))
    if left:
        sys.exit("unfilled tokens in the record: %s" % ", ".join(left))
    return rewrap(text)


def rewrap(text, width=100):
    """Prose paragraphs are re-wrapped after substitution, because a derived figure changes a line's length."""
    out, para, fence = [], [], False
    for line in text.split("\n"):
        if line.strip().startswith("```"):
            flush_para(para, out)
            out.append(line.rstrip())
            fence = not fence
            continue
        if line.lstrip().startswith(("- ", "* ")) and para:
            flush_para(para, out)
        if fence or not line.strip() or line.lstrip().startswith(("#", "|")):
            flush_para(para, out)
            out.append(line.rstrip())
            continue
        para.append(line)
    flush_para(para, out)
    return "\n".join(out)


def flush_para(para, out, width=100):
    if not para:
        return
    ind0 = para[0][:len(para[0]) - len(para[0].lstrip())]
    indn = ind0
    if len(para) > 1:
        indn = para[1][:len(para[1]) - len(para[1].lstrip())]
    if para[0].lstrip().startswith(("- ", "* ")) and indn == ind0:
        indn = " " * (len(ind0) + 2)
    body = " ".join(p.strip() for p in para)
    wrapped = textwrap.wrap(body, width=width, initial_indent=ind0, subsequent_indent=indn,
                            break_long_words=False, break_on_hyphens=False)
    out.extend(wrapped)
    del para[:]


def cond_rows(th):
    out = []
    for c in th["definitional"] + th["relational"]:
        out.append("| %s | %s | %s |" % (c["id"], c["title"], c["status"]))
    return "\n".join(out)


def census_rows(cen):
    """The per-condition table, one row per condition the census block names.

    The row set comes from the block's own `cond=` values, not from the list in this file, so a condition added to
    the census appears here on the next read and a condition dropped from it disappears.
    """
    pc = cen["per_condition"]
    return "\n".join("| %s | %d | %d | %d |" % (k, pc[k]["stated"], pc[k]["present"], pc[k]["none"])
                     for k in cen["conditions"])


def census_dist(cen):
    """The same table as one sentence, so the figures are greppable in a paragraph as well as in a row."""
    pc = cen["per_condition"]
    return ", ".join("%s in %d" % (k, pc[k]["present"]) for k in cen["conditions"])


def gh_rows(h):
    out = []
    for name, r in h["gh"].items():
        if r["held"]:
            out.append("| `%s` | held | %s | %s | %s | %s | %s |"
                       % (name, "[/%s](https://github.com/%s)" % (r["login"], r["login"]), r.get("type"),
                          r.get("created"), r.get("repos"),
                          cell("%s%s" % ((r.get("display") or "").strip(),
                                         " — " + ", ".join(r.get("repo_names") or [])[:70]))))
        else:
            out.append("| `%s` | not returned by the account read | - | - | - | - | read 404 at the account "
                       "endpoint, which GitHub also returns for a held-but-hidden login, so this row is the "
                       "read and not a guarantee |" % name)
    return "\n".join(out)


def hf_rows(h):
    out = []
    for name, r in h["hf"].items():
        out.append("| `%s` | %s | %s | %d | %d | %d | %s |"
                   % (name, r["http"], r["canonical"].rsplit("/", 1)[-1], max(r["models_count"], 0),
                      max(r["datasets_count"], 0), max(r["spaces_count"], 0),
                      "held" if r["held"] else "not held"))
    return "\n".join(out)


def cell(text):
    """A markdown table cell: a pipe inside a cell splits the row, so the read's own pipes are escaped."""
    return str(text).replace("|", "\\|").replace("\n", " ").strip()


def dns_rows(h):
    out = []
    for row in json.load(open(INV))["dns"]:
        label = row["label"]
        if label.endswith(".q") or label.endswith(".quantum"):
            continue
        rd = h["rdap"].get(label, {})
        status = ",".join(rd.get("status", []))[:60] if isinstance(rd.get("status"), list) else "-"
        title = {t["domain"]: t["title"] for t in json.load(open(INV))["served_titles"]}.get(label, "")
        title = " ".join(title.split())[:70]
        out.append("| `%s` | %s | %s | %s | %s |"
                   % (label, ", ".join(row["a"])[:44] or "no answer",
                      cell(rd.get("registrar") or "no registrar read"), cell(status or "-"),
                      cell((title + "...") if len(title) == 70 else (title or "-"))))
    return "\n".join(out)


def root_rows(h):
    out = []
    for tld, r in h["root"].items():
        out.append("| `.%s` | %s | %s | %s |"
                   % (tld, ", ".join(r["ns"])[:60] or "none", "yes" if r["delegated"] else "no",
                      r["control"][0] if r["control"] else "no answer for the random label"))
    return "\n".join(out)


def surface_cell(row, field, label):
    """One read as a table cell: a count when the route answered, the status when it did not.

    A failed fetch is not a zero. Printing the status keeps a surface whose host refused the ask out of the
    carrying count and out of the gap count, which is the difference between a register and an assertion.
    """
    hits, code = row.get(field), row.get(field.replace("hits", "http"), row.get("card_http"))
    if hits is None:
        return "%s (%s)" % (label, code)
    return str(hits)


def map_rows(em, kind):
    rows = [r for r in em["rows"] if r["kind"] == kind]
    out = []
    for r in sorted(rows, key=lambda x: (x["route"].split("/", 1)[-1] if "/" in x["route"] else x["route"]).lower()):
        slug = r["route"].split("/", 1)[-1]
        link = "[%s](%s)" % (slug, published_route(r["card_url"]))
        card = surface_cell(r, "card_hits", "no card")
        bytes_read = "{:,}".format(r["card_bytes"]) if r.get("card_bytes") else "-"
        if kind == "Space":
            out.append("| %s | %s | %s | %s | %s |"
                       % (link, card, surface_cell(r, "page_hits", "no page"),
                          surface_cell(r, "served_hits", "no answer"), bytes_read))
        elif kind == "GitHub record":
            out.append("| %s | %s | %s | %s |" % (link, r.get("card_ref") or "", card, bytes_read))
        else:
            out.append("| %s | %s | %s |" % (link, card, bytes_read))
    if not out:
        sys.exit("the placement read carries no %s rows, so this table would print a heading over an empty set"
                 % kind.lower())
    return "\n".join(out)


def published_route(raw_url):
    """The browser-facing route for a row, derived from the raw route the read fetched.

    A reader who wants the bytes is given the raw route in the commands section; a reader who wants to look at the
    surface is given the page it is served on. Both come from the same string the read used.
    """
    m = re.match(r"https://huggingface\.co/(spaces|datasets)/([^/]+/[^/]+)/raw/main/README\.md$", raw_url)
    if m:
        return "https://huggingface.co/%s/%s" % (m.group(1), m.group(2))
    m = re.match(r"https://raw\.githubusercontent\.com/([^/]+/[^/]+)/[^/]+/README\.md$", raw_url)
    if m:
        return "https://github.com/%s" % m.group(1)
    return raw_url


KIND_LABEL = {"Space": "Spaces", "GitHub record": "GitHub records", "Dataset": "Datasets"}


def map_branches(em):
    """The branches the GitHub card reads went through, counted off the rows rather than typed here.

    Two shortcuts are refused. A branch named HEAD was measured on 2026-12-14 serving the pre-push card of two
    estate records minutes after both were pushed, so a placement published hours earlier would be registered as
    absent. A single typed branch is 404 wherever a repository's default branch has another name, and a row that
    reads 404 carries no count at all.
    """
    rows = [r for r in em["rows"] if r["kind"] == "GitHub record"]
    missing = sorted(r["route"] for r in rows if not r.get("card_ref"))
    if missing:
        sys.exit("the GitHub card rows for %s record no branch the read resolved, so the register cannot publish a "
                 "route a reader can reproduce" % ", ".join(missing))
    if any(r["card_ref"] == "HEAD" for r in rows):
        sys.exit("a GitHub card row was fetched through HEAD, which was measured serving a pre-push card, so these "
                 "counts cannot be published as a placement register; re-run inventory.py, which resolves each "
                 "repository's own default branch")
    counts = {}
    for r in rows:
        counts[r["card_ref"]] = counts.get(r["card_ref"], 0) + 1
    return ", ".join("%s on %d of %d records" % (b, n, len(rows))
                     for b, n in sorted(counts.items(), key=lambda x: (-x[1], x[0])))


def map_counts(em):
    """The register's summary figures, each a count over the rows rather than a number written here."""
    rows = em["rows"]
    spaces = [r for r in rows if r["kind"] == "Space"]
    by_kind = {}
    for kind in ("Space", "GitHub record", "Dataset"):
        subset = [r for r in rows if r["kind"] == kind]
        by_kind[kind] = (len(subset), len([r for r in subset if r["card_hits"]]),
                         len([r for r in subset if r["card_hits"] == 0]),
                         len([r for r in subset if r["card_hits"] is None]))
    gaps = [r["route"] for r in rows if r["card_hits"] == 0]
    return {"total": len(rows), "carry": len([r for r in rows if r["card_hits"]]),
            "zero": len(gaps), "unreadable": len([r for r in rows if r["card_hits"] is None]),
            "spaces": len(spaces),
            "page_carry": len([r for r in spaces if r["page_hits"]]),
            "page_zero": [r["route"].split("/", 1)[-1] for r in spaces if r["page_hits"] == 0],
            "served_carry": len([r for r in spaces if r["served_hits"]]),
            "by_kind": by_kind, "gaps": gaps,
            "gap_phrase": ", ".join("`%s`" % g for g in sorted(gaps))}


def map_gap_sentence(mc):
    """The register's sentence about its zero rows, written from the rows rather than around them.

    The named list is the read's own, so the sentence has two shapes: a read that finds gaps prints each route,
    and a read that finds none prints the count and says the tables carry no zero row. A single template with an
    empty tail would print a colon and nothing after it.
    """
    if mc["gaps"]:
        return ("The cards that do not carry it are %d of %d: %s."
                % (mc["zero"], mc["total"], mc["gap_phrase"]))
    return ("The cards that do not carry it are %d of %d, so no row printed above is without a term count on its "
            "card." % (mc["zero"], mc["total"]))


def map_keep_sentence(mc):
    """The policy sentence for the zero rows, stated as coverage that is kept rather than as a list that exists."""
    if mc["gaps"]:
        return ("The rows at zero are kept in the register. They are surfaces of this estate that do not carry "
                "the name, and a placement register that lists only the placements states something untrue about "
                "its own coverage.")
    return ("No row is at zero on this read. A read that produced one would publish that row: a placement "
            "register that lists only the placements states something untrue about its own coverage.")


POSITION = """# What the designation is positioned against

@NAME@ is designated as the open, quantum-native platform for the substrate class the thermic record
defines. The positioning this file publishes is about that class and about dated artefacts. It is not a
comparison of capability between organisations, and it says nothing about any person.

## The positioning sentence

The estate's owner designates the platform in these terms: @NAME@ is the open platform for the class of
system that a capability announcement leaves out of the account, namely the substrate a mind has to run on.
It is published as a statement about a substrate class and about this estate's route to it. It names no
organisation and asserts no comparison between the capability of any party. Where a dated artefact is listed
below, its author is named there as the source of its own page.

## The two questions the sentence separates

An announcement reports what a system produced. The thermic record states what a substrate has to carry
before a word like sentience is used of it: @CONDS@ conditions, of which that record itself labels
@NOTGRADED@ as `declared, not graded`. @NAME@ is positioned on the second question, for the quantum-era
substrate on which those variables are measurable, and its surfaces are reachable through this estate's
naming layer and browser stack rather than through an HTTPS endpoint a conventional browser resolves on
its own.

## The two dated artefacts

| Artefact | Route | Date the source prints | What the source states |
|---|---|---|---|
| The estate's monograph deposit | [DOI @ZDOI@](https://doi.org/@ZDOI@) | @ZPUB@, record created @ZCREATED@ | "@ZTITLE@" |
| The announcement read beside it | [@AHOST@](@AURL@) | @ADATE@ | "@ALEAD@" |

The deposit row is the estate's own. It carries one file, `@ZFILE@`, at @ZSIZE@ bytes with the md5
`@ZMD5@` that the records API prints, and it is a `@ZTYPE@` listing `@ZSTATUS@`. The announcement row is
read from the party's own page at the same moment as every other figure in this file, and that page links
its artefacts for inspection: @ARTEFACTS@.

Both rows are dated, which is the whole reason they are published together. The estate's deposit predates
the announcement read beside it by @GAP@. Nothing in this ordering grades the work of the second party: a
prior deposit is a record of what was written down and when, and the two artefacts address different
problems in different registers.

## The bound each side states

The estate publishes its own limit rather than leaving it to be inferred. Its Yang-Mills priority card
says: "@YMBOUND@" The card is public at
[spaces/wpwakanda/yang-mills-priority](https://huggingface.co/spaces/wpwakanda/yang-mills-priority), and
this sentence is read from that card's own source at @YMBYTES@ bytes rather than restated here.

The bound this record adds: no claim in `@REPO@` is presented as a proof of a Millennium problem, and no
claim here is presented as a capability comparison with any organisation. Where a third party is named, the
comparison is about the artefact and the dates.

## Re-deriving this file

`python3 inventory.py` writes the three reads this file depends on into `name-inventory.json`
(`position.zenodo`, `position.announcement`, `position.estate_bound`), and `python3 make_record.py` refuses
the build when any of them is empty. `python3 check_opensi.py` re-runs the asks and refuses the record when
a published row and a fresh read disagree.
"""


STATUS = """# Read dates and what each one bounds

Every dated figure in this repository comes from one of the reads below. A row is a statement about the
moment its read was taken, and `check_opensi.py` refuses the record when the published row and a fresh
read disagree.

| Read | Taken | Instrument | What it bounds |
|---|---|---|---|
| Holder inventory | @READAT@ | `inventory.py` | The GitHub, Hugging Face, DNS, RDAP and served-title rows in NAME-INVENTORY.md |
| Conditions record | commit `@THEMPIN@`, @THEMDATE@ | `git show` over aevov/thermics | The @CONDS@ conditions and the status each row prints, including the @NOTGRADED@ rows labelled not graded |
| Source papers | commit `@PAPERPIN@` | `git show` plus `pdftotext` over aevov/auf-papers | The two definition sentences and the papers' own bound quoted in README.md |
| Naming specification | commit `@QNSPIN@` | `git show` over aevov/qns-specification | The register, resolve and extension route lines cited in README.md |
| Resolver reachability | @READAT@ | `inventory.py` | Whether the naming route is stated as live. On this read it is stated as specified and not reached |
| Laws card | @READAT@ | HTTP read of the Space's card bytes | The @LAWSBYTES@ bytes and the digest quoted for the six governance sentences |
| Positioning | @READAT@ | `inventory.py` | The two dated artefact rows and the bound sentence in POSITION.md. The deposit read took @ZASKS@ |
| Placement register | @MAPREAD@ | `inventory.py`, one fetch per surface route | The counts in ESTATE-MAP.md: @MAPTOTAL@ surfaces read, @MAPCARRY@ carrying the name on their card, @MAPZERO@ at zero |
| Condition census | commit `@CENPIN@`, @CENDATE@ | `inventory.py`, one read of the C-06 dossier bytes at that commit | The @CENTHART@ third-party artefact rows and @CENTHCELLS@ cell rows behind the counts in README.md and DESIGNATION.md, including the @CENTHSTATED@ cells that state a condition |

| Route | Read on this date | Result of the read |
|---|---|---|
| @GHROUTES@ | @READAT@ | the repository routes this designation is placed on |
| @SPACEN@ Space routes, each asked twice | @READAT@ | @SPACESERVED@ serves the pages this record routes to and @SPACEABSENT@ answer as absent, beside the random-slug control that separates a free route from a private one |

## What moves when a read is re-taken

Re-running `inventory.py` changes `read_at`. The designation day @DESISO@ stays fixed, because the owner
directed the name on that day and every surface in the estate prints it; the read stamps do not, because the
holder table and the placement register describe the name system as it stood when they were fetched. So
`make_record.py` refuses a build on three tests of each stamp, for the inventory read and the register read
separately. A stamp whose day is earlier than @DESISO@ describes a period before the name was directed. A stamp
whose day is later than the build's own UTC date was not written by any run of `inventory.py` on this machine.
A stamp older than @READFRESH@ day at the moment of the build reports a count the estate has since moved past,
and the repair is a fresh read rather than an edit to the printed number. The three commit rows above name the
commit that last wrote the cited file, read as `git log -1 --format=%H HEAD -- <path>`, not the branch head: a
later commit touching some other file in that repository moves no pin here, because it did not move the bytes
this record digested. A third party may
register, rename or republish a holder at any time; the rows above state what was returned on the date
named beside them.
"""


MAP = """# Where the designation is placed across the estate

This file is a register of placement. It states which surfaces this estate publishes carry the name
@NAME@, and how many times each carries it. Every row is read: `inventory.py` fetched the bytes of each route
on @MAPREAD@ and counted the term in them, and `make_record.py` wrote the tables below from those rows.

@MAPKEEP@

## How the row set and each count are obtained

- The surfaces are every Hugging Face or GitHub route named by the estate's own index page, together with every
  Space in the owner's public listing. The index page was read as @MAPINDEXBYTES@ bytes of
  `@MAPINDEXURL@`, which named @MAPINDEXROUTES@ routes; the listing at
  `https://huggingface.co/api/spaces?author=@MAPOWNER@` answered @MAPLISTING@ and carries @MAPSPACETOTAL@
  Spaces. A lane added to the estate index appears in this file on the next read with no edit to the instrument.
- The card read is that surface's `README.md` at its repository route, and the page read is a Space's
  `index.html` at the same route. Both are taken from the repository route rather than the served page, because
  a static Space adds its own markup to an HTML body and a byte count off the served page describes that markup
  rather than the file.
- The served column is the Space's own host root, `https://@MAPOWNER@-<slug>.static.hf.space/`, fetched as a
  body. It is published beside the repository read because it is the route a reader arrives on, and the two
  counts differ by the markup the host injects.
- The count is occurrences of the pattern `@MAPTERM@`, matched case-insensitively over the bytes fetched, so the
  three written forms of the name (`opensi`, `open si`, `open-si`) are counted by one rule.
- A GitHub card is read at the branch that repository reports as its default, which is the Branch column of the
  record table: @MAPBRANCHES@. Two shortcuts are refused here. `HEAD` was measured on 2026-12-14 serving the
  pre-push card of two estate records minutes after both were pushed, which would register a placement published
  hours earlier as absent, and one typed branch answers 404 wherever the default has another name.
- Two controls travel with the tables. A route assembled at random under the same namespace,
  `@MAPCTRL@`, answered @MAPCTRLHTTP@, which is the shape that separates a surface with nothing behind it from a
  surface that carries the name zero times. This record's own card, `@MAPPOSROUTE@`, counted
  @MAPPOS@ occurrences; a counter reporting zero there is a broken counter rather than an absent placement, and
  the build stops on it.
- Where a route did not answer 200 the row prints that status instead of a count, so a refused read is neither
  counted as a placement nor as a gap.

## Spaces

| Surface | Card | Index page | Served page | Card bytes |
|---|---|---|---|---|
@MAPSPACEROWS@

## GitHub records

| Surface | Branch | Card | Card bytes |
|---|---|---|---|
@MAPGHROWS@

## Dataset cards

| Surface | Card | Card bytes |
|---|---|---|
@MAPDATASETROWS@

## What the register states today

@MAPCARRY@ of @MAPTOTAL@ surfaces carry the name on their card, and @MAPPAGECARRY@ of the @MAPSPACETOTAL@
Spaces carry it on their index page. By surface kind: @MAPBYKIND@. Routes that answered something other than 200
at this read: @MAPUNREADABLE@, each printed with its status rather than a count.

@MAPGAPLINE@

## Reading a row back

Each figure in the tables is one command:

```
curl -s https://huggingface.co/spaces/@MAPOWNER@/<slug>/raw/main/README.md \\
  | tr '\\n' ' ' | grep -oiE 'open[ -]?si' | wc -l
```

The `tr` is there because the counted pattern allows a break between the two words, which is what `@MAPTERM@`
means: a page that sets `Open` at the end of one line and `SI` at the start of the next carries the name once.
Flattening the newlines first reproduces the read; on the surfaces in these tables the two forms of the command
agree, and they can differ on a page that hyphenates the name across a line.

For a GitHub record substitute
`https://raw.githubusercontent.com/@GHUSER@/<repo>/<branch>/README.md`, where `<branch>` is the one printed in
that row's Branch column, and for the page column substitute `raw/main/index.html`.
`python3 check_opensi.py --live-map` repeats the ask for every row in this file and refuses the record when a
published figure and a fresh read disagree.

## What this register does not state

- No limit on anyone else's use of the words. A placement on this register says where this estate writes its own
  name. The designation rests on substrate conditions published with a status on each row in
  [README.md](README.md), and general, commercial and political use of the words by other parties is not
  contested here.
- No count of pages beyond the index page. Each Space in this estate publishes several pages, and the served
  column reads the one a reader arrives on. A lane's internal pages are graded by that lane's own checker, which
  is named in the records this estate cites.
- No ranking of the surfaces. A row carrying the name once and a row carrying it twenty times are both placements;
  the number is a count of occurrences in fetched bytes and measures nothing else.
"""


def main():
    if not os.path.isfile(INV):
        sys.exit("no name inventory at %s: run inventory.py first" % INV)
    inv = json.load(open(INV))
    read_at = inv["read_at"]
    today = time.strftime("%Y-%m-%d", time.gmtime())
    read_age("name inventory", read_at, today)
    th, pp, qn, lw = read_thermics(), read_papers(), read_qns(), read_laws()
    h = holders(inv)
    if not h["resolving"]:
        sys.exit("no domain label resolved, so the holder table would publish a claim of universal "
                 "registration from an empty read")
    p1, p2 = pp["pdfs"]
    consts = th["definitional"]
    rels = th["relational"]
    silent = [c["id"] for c in consts if not c["status"]]
    if silent:
        sys.exit("the thermic record prints no Status line inside %s, so a condition would be published here "
                 "with a status chosen by this generator" % ", ".join(silent))
    res = inv.get("resolver", {})
    ask = next((a for a in res.get("resolve", []) if a["name"] == "opensi.q"), None)
    host = next((x for x in res.get("hosts", []) if x["host"] == "qns.cr8os.cloud"), None)
    if ask is None or host is None:
        sys.exit("the inventory carries no resolver read, so the naming route would be published as live "
                 "without the ask that grades it")
    titles = {t["domain"]: t["title"] for t in inv["served_titles"]}
    seen, orgs = set(), []
    for r in h["gh"].values():
        key = (r.get("login") or "").lower()
        if r["held"] and key and key not in seen:
            seen.add(key)
            orgs.append(r["login"])
    orgs.sort(key=str.lower)
    asked = {t["domain"] for t in inv["served_titles"]}
    doms = [x for x in inv["dns"] if x["label"] in asked]
    qns_free = [x["label"] for x in inv["dns"]
                if x["label"] not in asked and not x["resolved"]]
    if not qns_free:
        sys.exit("the dns read resolves the QNS forms, so the sentence recording their absence would be stale")
    quoted = ["opensi.net", "opensi.dev"]
    for q in quoted:
        if not (titles.get(q) or "").strip():
            sys.exit("the served-title read gives %s no title, so this record cannot quote one for it" % q)
    NUMWORD = {1: "one", 2: "two", 3: "three", 4: "four", 5: "five", 6: "six", 7: "seven"}
    sale = [t["domain"] for t in inv["served_titles"] if "for sale" in (t["title"] or "").lower()]
    if not sale:
        sys.exit("no served title reads as a sale listing, so the sale sentence would be typed rather than read")
    acct = inv.get("estate_account") or {}
    if not acct.get("created") or "SI" not in (acct.get("display") or ""):
        sys.exit("the estate account read gives no creation date or no abbreviation in its display name, so the "
                 "row naming the estate's GitHub surface would be asserted rather than read")
    em = inv.get("estate_map") or {}
    if not em.get("rows"):
        sys.exit("the name inventory carries no estate_map rows, so the placement register would publish counts "
                 "no read produced: run inventory.py")
    ctl = em.get("control") or {}
    if ctl.get("http") == 200:
        sys.exit("the random control route %s answered 200, so a 200 on a surface separates nothing and the "
                 "register's zeros are unreadable" % ctl.get("route"))
    if not em.get("positive_hits"):
        sys.exit("the estate's own designation card %s counts no occurrence of the term, so the counting rule is "
                 "broken and every figure in the register would be a reading of the instrument"
                 % em.get("positive"))
    if "%s/%s" % (REPO_ID.split("/")[0], REPO_ID.split("/")[1]) not in {r["route"] for r in em["rows"]}:
        sys.exit("the register read no row for %s, so the surface that defines the designation is absent from "
                 "the map of where it is placed" % REPO_ID)
    if em.get("index_http") != 200 or em.get("index_bytes", 0) < 2000:
        sys.exit("the estate index read recorded in the inventory answered %s over %s bytes, so the row set this "
                 "register is derived from has nothing behind it" % (em.get("index_http"), em.get("index_bytes")))
    unlisted = sorted(set(em.get("listing_spaces") or []) - {r["route"] for r in em["rows"]})
    if unlisted:
        sys.exit("the owner's Space listing carries %s with no row in the register, so the published totals would "
                 "state a coverage the read did not establish" % ", ".join(unlisted))
    # The register's rows are the fetches this one stamp records, so it carries its own age bound: a build whose
    # top-level read is fresh and whose map read is old would print counts no run took.
    read_age("placement register read", em["read_at"], today)
    # The census section prints a zero as its headline figure, so every number in it is read here rather than
    # carried from the dossier's prose. A grid that is not full, or a condition list that disagrees with the
    # thermics record, would make the count a sentence about some other set of cells.
    cen = inv.get("census") or {}
    census_ids = [c["id"] for c in consts + rels]
    if not cen.get("third_cells"):
        sys.exit("the inventory carries no census read, so the section counting the conditions across published "
                 "systems would publish figures no read produced: run inventory.py")
    if cen.get("conditions") != census_ids:
        sys.exit("the census block at %s names %s while the thermics record prints %s, so the per-condition table "
                 "and the condition table above it would grade different sets"
                 % (cen.get("short"), ", ".join(cen.get("conditions") or []), ", ".join(census_ids)))
    if cen["cells"] != cen["artefacts"] * len(census_ids):
        sys.exit("the census block carries %d cells over %d artefacts and %d conditions, which is not one cell per "
                 "artefact and condition as the section describes it"
                 % (cen["cells"], cen["artefacts"], len(census_ids)))
    if cen["third_present"] + cen["third_none"] + cen["third_stated"] != cen["third_cells"]:
        sys.exit("%d of %d third-party cells are graded, so the present and none figures below would not sum to the "
                 "count of rows" % (cen["third_present"] + cen["third_none"] + cen["third_stated"],
                                    cen["third_cells"]))
    if cen["third_stated"]:
        sys.exit("%d third-party cells state a condition, so the sentence reading the count as a claim about "
                 "requirements has to be rewritten against the new figure before it is published"
                 % cen["third_stated"])
    own_cells = cen["cells"] - cen["third_cells"]
    if not own_cells or cen["own_stated"] + cen["own_present"] != own_cells:
        sys.exit("the estate's own rows cover %d of %d cells in the block, so the acceptance-side control that "
                 "separates a zero from a broken instrument is unreadable" % (own_cells, cen["cells"]))
    rm = {
        "NAME": NAME, "LONG": DESIGNATED_LONG, "REPO": REPO_ID, "SPACE": SPACE_ID, "HOST": SPACE_HOST,
        "READAT": read_at, "AUTHOR": AUTHOR, "ORG": ORG, "PAPERPIN": pp["pin"][:7],
        # The placement register is read in the same run as the holders, so the row naming it carries its own
        # date rather than the date of the row it sits beside in README.md.
        "MAPREAD": em["read_at"], "MAPSURFACES": len(em["rows"]),
        "MAPCARRYS": len([r for r in em["rows"] if r["card_hits"]]),
        "P1PATH": p1["path"], "P1BYTES": p1["bytes"], "P1SHA": p1["sha"], "P1COMMIT": p1["commit"],
        "P1SEC": "§" + p1["section"], "P1DEFN": p1["defn"], "PBOUND": p1["bound"],
        "P2LAYERS": p2["layers"], "P2DEFN": p2["defn"],
        "P1DATE": p1["date"], "P2PATH": p2["path"], "P2BYTES": p2["bytes"], "P2SHA": p2["sha"],
        "P2COMMIT": p2["commit"], "P2DATE": p2["date"],
        "THEMPIN": th["short"], "THEMDATE": th["date"], "THEMSHA": th["sha"][:24], "THEMBYTES": "{:,}".format(th["bytes"]),
        "CONDS": th["conditions"], "CONDROWS": cond_rows(th),
        "NOTGRADED": th["not_graded"], "DECLARED": len([c for c in consts if c["status"] == "declared"]),
        "SENT": th["sentience"], "SENTHI": th["sentience_hi"],
        "SAPI": th["sapience"], "LAWSBYTES": "{:,}".format(lw["bytes"]), "LAWSSHA": lw["sha"][:24],
        "QNSPIN": qn["short"], "QNSDATE": qn["date"], "QNSCOMMITS": qn["commits"], "QNSFIRST": qn["first"],
        "QNSREG": qn["register_line"], "QNSRES": qn["resolve_line"], "QNSEXT": qn["extension_line"],
        "RESADDR": "no address" if not host["resolved"] else ", ".join(host["a"]),
        "RESEQ": ("no connection" if ask["http"] == 0
                  else "HTTP %s over %d bytes" % (ask["http"], ask["bytes"])),
        "GHORGS": "%d GitHub logins (%s)" % (len(orgs), ", ".join("`%s`" % o for o in orgs)),
        "DOMS": sum(1 for x in doms if x["resolved"]), "DOMTOTAL": len(doms),
        "SERVED": (NUMWORD.get(len([t for t in inv["served_titles"] if (t["title"] or "").strip()]),
                               str(len([t for t in inv["served_titles"] if (t["title"] or "").strip()])))).title(),
        "NQUOTED": NUMWORD.get(len(quoted), str(len(quoted))),
        "QNSFREE": " and ".join("`%s`" % q for q in qns_free),
        "SALE": ", ".join("`%s`" % s for s in sale),
        "HFHOLDER": "%d Hugging Face logins" % len(h["hf_held"]),
        "DEVCLAIM": (titles.get("opensi.dev", "") or "no title read")[:58],
        "INSTITUTE": (titles.get("opensi.net", "") or "no title read")[:58],
        # The census figures are counts of the dossier's own rows, read in the same run as the holders.
        "CENREPO": cen["repo"], "CENPIN": cen["short"], "CENPATH": cen["path"], "CENDATE": cen["date"],
        "CENBYTES": "{:,}".format(cen["bytes"]), "CENSHA": cen["sha16"], "CENBLOCK": cen["block_lines"],
        "CENTHART": cen["third_artefacts"], "CENTHPARTIES": cen["third_parties"],
        "CENTHCELLS": cen["third_cells"], "CENTHSTATED": cen["third_stated"],
        "CENTHPRESENT": cen["third_present"], "CENTHNONE": cen["third_none"],
        "CENOWNSTATED": cen["own_stated"], "CENDIST": census_dist(cen), "CENROWS": census_rows(cen),
    }
    sp = route_phrase(h["routes"])
    im = {
        "READAT": read_at, "GHROWS": gh_rows(h), "HFROWS": hf_rows(h), "DNSROWS": dns_rows(h),
        "ROOTROWS": root_rows(h), "SPACE": SPACE_ID,
        "RESROWS": "\n".join("| `%s` | %s | %s |"
                             % (x["host"], ", ".join(x["a"]) or "no answer",
                                {"qns.cr8os.cloud": "the register and resolve routes it documents",
                                 "docs.qns.cr8os.cloud": "the documentation host named at README.md:%d"
                                                         % qn["docs_line"],
                                 "cr8os.cloud": "the estate host the naming service is published under",
                                 "my.quantumcloud.one": "the updated-information route named at README.md:%d"
                                                        % qn["updated_line"]}
                                .get(x["host"], "named in the specification"))
                             for x in res.get("hosts", [])),
        "RESASKS": "\n".join("| `%s` | %s | %s |"
                             % (a["name"], a["url"],
                                "no connection, so no answer was returned to grade" if a["http"] == 0
                                else "HTTP %s over %d bytes: %s" % (a["http"], a["bytes"], a["first"][:60]))
                             for a in res.get("resolve", [])),
        "QNSREG": qn["register_line"], "QNSRES": qn["resolve_line"], "QNSPIN": qn["short"],
        "RESSUM": ("The resolve host returned no address on this read, so this file states the naming route as "
                   "specified in `aevov/qns-specification` and not as reached. The example name in the "
                   "specification's own line was asked beside `opensi.q` and returned the same shape, so the "
                   "empty answer is a property of the host read and not of this name."
                   if not host["resolved"] else
                   "The resolve host answered on this read; the row above carries what the route returned for "
                   "this name and for the specification's example."),
        "GHOPENSICREATED": h["gh"]["opensi"].get("created", ""),
        "GHOPENSITYPE": h["gh"]["opensi"].get("type", ""),
        "ACCLG": acct["login"], "ACCTYPE": acct["type"], "ACCREATED": acct["created"],
        "ACCDISPLAY": acct["display"],
        "GHOPENSIPUSHED": h["gh"]["opensi"].get("last_push", ""),
        "GHOPENSIREPOS": ", ".join(h["gh"]["opensi"].get("repo_names") or []),
        "GHROUTES": ", ".join("%s (%s)" % (r["route"], "held" if r["taken"] else "not served")
                              for r in h["routes"] if r["host"] == "github.com"),
        # Typed counts decay: a route added to the inventory's ask list leaves the sentence naming the old number
        # published and true-looking. The partition is read from the same rows the two asks were recorded on.
        "SPACEN": len(space_rows(h["routes"])),
        "SPACESERVED": len([r for r in space_rows(h["routes"]) if r["auth_http"] == 200]),
        "SPACEABSENT": len([r for r in space_rows(h["routes"]) if r["auth_http"] != 200]),
        "HFSPACEROUTES": sp[0],
        "HFANON": sp[1],
        "HFAUTH": sp[2],
        "HFCTRLROUTE": sp[3],
        "HFPLACED": sp[4],
        "HFCTRL": [r["control_http"] for r in h["hf"].values()][0],
        "HFMODELS": h["hf"]["opensi"]["models_count"],
        "HFMODELNAMES": ", ".join(h["hf"]["opensi"]["models_ids"]),
        "CTRLS": "no answer" if not h["controls_resolving"] else ", ".join(h["controls_resolving"]),
        "DNSCOUNT": len(h["resolving"]), "DNSTOTAL": len(doms),
    }
    pos = inv.get("position") or {}
    zen, ann, ym = pos.get("zenodo") or {}, pos.get("announcement") or {}, pos.get("estate_bound") or {}
    for label, row, need in (("Zenodo records API", zen, ("doi", "title", "published", "created", "files", "attempts")),
                             ("the announcement page", ann, ("date", "date_iso", "lead", "artefacts", "url")),
                             ("the estate's priority card", ym, ("sentence", "bytes"))):
        missing = [k for k in need if not row.get(k)]
        if missing:
            sys.exit("%s returned no %s, so POSITION.md would publish a dated claim it has not read"
                     % (label, ", ".join(missing)))
    zfile = zen["files"][0]
    gap = months_between(ann["date_iso"], zen["published"])
    pm = {"NAME": NAME, "REPO": REPO_ID, "CONDS": th["conditions"], "NOTGRADED": th["not_graded"],
          "ZDOI": zen["doi"], "ZASKS": "%d ask%s" % (zen["attempts"], "" if zen["attempts"] == 1 else "s"),
          "ZPUB": zen["published"], "ZCREATED": zen["created"], "ZTITLE": zen["title"],
          "ZFILE": zfile["name"], "ZSIZE": "{:,}".format(int(zfile["size"])),
          "ZMD5": str(zfile["md5"]).replace("md5:", ""), "ZTYPE": zen.get("type") or "record",
          "ZSTATUS": zen.get("status") or "unknown",
          "AURL": ann["url"], "AHOST": re.sub(r"^https?://", "", ann["url"]).rstrip("/"),
          "ADATE": ann["date"], "ALEAD": ann["lead"], "GAP": gap,
          "ARTEFACTS": ", ".join("`%s`" % u for u in ann["artefacts"]),
          "YMBOUND": ym["sentence"], "YMBYTES": ym["bytes"]}
    mc = map_counts(em)
    if mc["total"] != len(em["rows"]):
        sys.exit("the register's totals cover %d rows against %d read, so a surface kind is uncounted"
                 % (mc["total"], len(em["rows"])))
    mm = {
        "NAME": NAME, "MAPREAD": em["read_at"], "MAPINDEXURL": em["index_url"],
        "MAPINDEXBYTES": "{:,}".format(em["index_bytes"]), "MAPINDEXROUTES": em["index_routes"],
        "MAPOWNER": SPACE_ID.split("/")[0], "MAPLISTING": em["listing_http"],
        "MAPSPACETOTAL": mc["spaces"], "MAPTERM": em["term_pattern"],
        "MAPCTRL": ctl.get("route"), "MAPCTRLHTTP": ctl.get("http"),
        "MAPPOSROUTE": em["positive"], "MAPPOS": em["positive_hits"],
        "MAPSPACEROWS": map_rows(em, "Space"), "MAPGHROWS": map_rows(em, "GitHub record"),
        "MAPDATASETROWS": map_rows(em, "Dataset"),
        "MAPCARRY": mc["carry"], "MAPTOTAL": mc["total"], "MAPPAGECARRY": mc["page_carry"],
        "MAPZERO": mc["zero"], "MAPUNREADABLE": mc["unreadable"],
        "MAPGAPLINE": map_gap_sentence(mc), "MAPKEEP": map_keep_sentence(mc),
        "MAPBRANCHES": map_branches(em),
        "MAPBYKIND": "; ".join("%s: %d read, %d carrying, %d at zero, %d unreadable"
                               % (KIND_LABEL[kind], *mc["by_kind"][kind])
                               for kind in ("Space", "GitHub record", "Dataset")
                               if mc["by_kind"][kind][0]),
        "GHUSER": REPO_ID.split("/")[0],
    }

    out_readme = fill(README, rm)
    out_inventory = fill(INVENTORY, im)
    out_position = fill(POSITION, pm)
    out_map = fill(MAP, mm)
    sm = dict(im)
    sm.update(rm)
    sm.update({"DESISO": DESIGNATED_ISO, "ZASKS": pm["ZASKS"], "MAPREAD": em["read_at"],
               "READFRESH": READ_FRESH_DAYS,
               "MAPTOTAL": mc["total"], "MAPCARRY": mc["carry"], "MAPZERO": mc["zero"]})
    out_status = fill(STATUS, sm)
    for fname, body in (("README.md", out_readme), ("NAME-INVENTORY.md", out_inventory),
                        ("POSITION.md", out_position), ("STATUS.md", out_status),
                        ("ESTATE-MAP.md", out_map)):
        with open(os.path.join(HERE, fname), "w", encoding="utf-8") as fh:
            fh.write(body)
    print("records %d B | inventory %d B | position %d B | status %d B"
          % (len(out_readme.encode()), len(out_inventory.encode()), len(out_position.encode()),
             len(out_status.encode())))
    print("read | thermics %s %s conds %d not_graded %d bands %s/%s/%s"
          % (th["short"], th["date"], th["conditions"], th["not_graded"], th["sentience"],
             th["sentience_hi"], th["sapience"]))
    print("read | papers pin %s manifest %d rows bytes %s/%s" % (pp["pin"][:7], pp["manifest_rows"],
                                                                 p1["bytes"], p2["bytes"]))
    print("read | qns %s first %s commits %d lines %s/%s/%s" % (qn["short"], qn["first"], qn["commits"],
                                                                qn["register_line"], qn["resolve_line"],
                                                                qn["extension_line"]))
    print("read | laws %d B sha %s | held gh %d free gh %d | domains %d controls %d | root %s free %s"
          % (lw["bytes"], lw["sha"][:12], len(h["held"]), len(h["free"]), len(h["resolving"]),
             len(h["controls_resolving"]), ",".join(h["delegated"]), ",".join(h["not_delegated"])))
    print("estate routes free: %s" % (", ".join(h["estate_free"]) or "none, every route already serves"))
    print("read | estate map %s over %d surfaces: %d carrying, %d at zero, %d unreadable, %d of %d Spaces "
          "carrying on their index page (index %d routes, control %s)"
          % (em["read_at"], mc["total"], mc["carry"], mc["zero"], mc["unreadable"], mc["page_carry"],
             mc["spaces"], em["index_routes"], ctl.get("http")))
    print("map | %d B, %d Space rows, %d GitHub rows, %d dataset rows"
          % (len(out_map.encode()), len([r for r in em["rows"] if r["kind"] == "Space"]),
             len([r for r in em["rows"] if r["kind"] == "GitHub record"]),
             len([r for r in em["rows"] if r["kind"] == "Dataset"])))
    print("read | census %s %s %d B sha %s block %d rows: %d third-party artefacts over %d parties on %d cells, "
          "%d present, %d none, %d stated, own %d stated / %d present over %d artefacts"
          % (cen["short"], cen["date"], cen["bytes"], cen["sha16"], cen["block_lines"],
             cen["third_artefacts"], cen["third_parties"], cen["third_cells"], cen["third_present"],
             cen["third_none"], cen["third_stated"], cen["own_stated"], cen["own_present"],
             cen["own_artefacts"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
