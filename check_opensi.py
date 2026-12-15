#!/usr/bin/env python3
"""Grade the Open SI records against the reads they publish.

The repository's claim is that every dated figure in README.md, NAME-INVENTORY.md, POSITION.md, STATUS.md and
ESTATE-MAP.md is derived rather than typed. This instrument checks that in three ways: it rebuilds the records
from the committed inventory and requires the rebuild to be byte-identical, it re-derives individual
anchors from the pinned sources and requires the published string to contain them, and it edits the
inventory in memory and requires the generator to refuse. A cell that passes without firing is reported
as unfireable, because a check that cannot fail on a wrong read is not grading the read.

ESTATE-MAP.md is graded from its own side as well: the published tables are read back out of the file and
compared column by column to the inventory's rows, so a retyped count, a deleted row or a total that no longer
adds up fails even though the generator would still rebuild it.

The condition census is graded from the dossier's bytes. `census_cells()` reads
`comparisons/C-06-si-condition-census.md` out of the local clone at the commit the records cite, recounts the
`ART`, `COND` and `SUMMARY` lines in its fenced block, and requires README.md and DESIGNATION.md to print the
recount. DESIGNATION.md is written by hand, so that is the cell which notices a stale typed figure.

The commit each citation names is graded by `pin_cells()`. The record routes three files in three other
repositories, and the estate's rule is the commit that last wrote the cited file rather than the branch head, so the
cell asks for that commit through `git rev-list -1 HEAD -- <path>` while the generator reaches it through
`git log -1 --format=%H`. Six rows then retype a pin, a date, a commit count, one route, and the generator's own read,
and each names the condition under which it can fire: one repository's head is its writer commit today, so the head
row there reports that it cannot distinguish the two rather than passing on a comparison that graded nothing.

The age bounds on a read are graded by `read_age_cells()`. The generator freezes the designation day and bounds
each read stamp against it, against the build's own UTC date and against a published freshness window, so the cell
calls `make_record.read_age` at the edge of each bound with dates derived from that module's own constants, and
requires STATUS.md to state the bounds it enforces. Two of the three bounds cannot be reached through a full build
on every day (a stamp old enough to fall outside the window can also fall before the designation), which is why the
boundary is read directly rather than only through `build()`.

    python3 check_opensi.py            # form, drift, anchor, register, census, mutation and sensitivity cells
    python3 check_opensi.py --live     # also re-run inventory.py and report which rows moved
    python3 check_opensi.py --live-map # also refetch every route the register prints
"""

import datetime
import hashlib
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
RECORDS = ["README.md", "NAME-INVENTORY.md", "POSITION.md", "STATUS.md", "ESTATE-MAP.md"]
SOURCE_CLONES = ["thermics-repo", "auf-papers", "qns-specification", "physics-of-intelligence"]
# This record's own row in the placement register. The generator refuses a build whose own card counts no
# occurrence of the term, so the sensitivity edits below change some other row's read instead.
OWN_ROUTE = "aevov/opensi"
# The clause the generator writes when the read produces no zero row, matched on its own words so the cell asks
# whether the file states the coverage rather than whether a number prints.
NO_GAP_PHRASE = "so no row printed above is without a term count on its card"
# The register's policy sentence on its own zero rows. It has two shapes because the coverage it describes is a
# read's state, so the cell can require the one the rows give rather than accept either.
KEEP_GAP_PHRASE = "The rows at zero are kept in the register"
KEEP_NONE_PHRASE = "No row is at zero on this read"
FAILS = []


def report(cell, ok, detail):
    print("%-4s %-26s %s" % ("ok" if ok else "FAIL", cell, detail))
    if not ok:
        FAILS.append(cell)


def read(path):
    with open(os.path.join(HERE, path), encoding="utf-8") as fh:
        return fh.read()


def flat(text):
    """A record with its line wrapping removed, so a quoted span is matched on its own words."""
    return " ".join(text.split())


def fence_mask(text):
    """Which lines sit inside a fenced code block.

    The placement register publishes the one command that reproduces each of its figures, and that command's
    continuation lines begin with a pipe and run past the prose width. Grading them as table rows or as prose
    would report a fault in a file whose tables are regular, so the two form cells read prose only.
    """
    open_, mask = False, []
    for line in text.splitlines():
        if line.startswith("```"):
            open_ = not open_
            mask.append(True)
            continue
        mask.append(open_)
    return mask


def build(tree, inventory):
    """Run the generator over a copy of the lane and return (rc, stdout+stderr)."""
    env = dict(os.environ, OPENSI_SCRATCH=os.environ.get("OPENSI_SCRATCH", os.path.dirname(HERE)))
    with open(os.path.join(tree, "name-inventory.json"), "w", encoding="utf-8") as fh:
        fh.write(inventory)
    proc = subprocess.run([sys.executable, os.path.join(tree, "make_record.py")],
                          capture_output=True, cwd=tree, env=env, text=True)
    return proc.returncode, proc.stdout + proc.stderr


def temp_tree():
    tree = tempfile.mkdtemp(prefix="opensi-check-")
    for name in os.listdir(HERE):
        if name.endswith(".py") or name == "name-inventory.json":
            shutil.copy2(os.path.join(HERE, name), os.path.join(tree, name))
    return tree


def form_cells():
    for name in RECORDS:
        path = os.path.join(HERE, name)
        if not os.path.isfile(path) or os.path.getsize(path) == 0:
            report("present:" + name, False, "missing or empty")
            continue
        text = read(name)
        left = sorted(set(re.findall(r"@[A-Z0-9]+@", text)))
        report("no-token:" + name, not left, "leftover %s" % ", ".join(left) if left
               else "%d B, no unfilled token" % len(text.encode()))
        lines, fenced = text.splitlines(), fence_mask(text)
        # A route published as one markdown link is a single token, so no wrap width makes the line shorter. The
        # cell grades the lines the generator could re-wrap and leaves those alone.
        wide = [i for i, (l, in_fence) in enumerate(zip(lines, fenced), 1)
                if len(l) > 100 and not in_fence and not l.lstrip().startswith("|") and "`" not in l[:4]
                and " " in l.strip()]
        report("width:" + name, not wide, "lines over 100 columns: %s" % wide[:6] if wide
               else "every prose line within 100 columns")
        blocks, cur = [], []
        for i, (l, in_fence) in enumerate(zip(lines, fenced), 1):
            if l.lstrip().startswith("|") and not in_fence:
                cur.append((i, len(re.split(r"(?<!\\)\|", l))))
            elif cur:
                blocks.append(cur)
                cur = []
        if cur:
            blocks.append(cur)
        ragged = ["table at line %d: %s" % (b[0][0], sorted({n for _, n in b}))
                  for b in blocks if len({n for _, n in b}) > 1]
        report("table:" + name, not ragged,
               "%d tables, uniform column counts" % len(blocks) if not ragged
               else "ragged: %s" % "; ".join(ragged))


def drift_cell():
    tree = temp_tree()
    try:
        raw = open(os.path.join(HERE, "name-inventory.json"), encoding="utf-8").read()
        rc, out = build(tree, raw)
        if rc:
            report("drift", False, "the committed inventory does not rebuild: %s" % out.strip()[:160])
            return
        moved = [n for n in RECORDS
                 if open(os.path.join(tree, n), encoding="utf-8").read() != read(n)]
        report("drift", not moved, "rebuilt byte-identical" if not moved
               else "published and rebuilt disagree: %s" % ", ".join(moved))
    finally:
        shutil.rmtree(tree, ignore_errors=True)


def anchor_cells():
    import json
    inv = json.load(open(os.path.join(HERE, "name-inventory.json"), encoding="utf-8"))
    readme, invmd, posmd = read("README.md"), read("NAME-INVENTORY.md"), read("POSITION.md")
    rflat, pflat = flat(readme), flat(posmd)
    scratch = os.environ.get("OPENSI_SCRATCH", os.path.dirname(HERE))

    # The papers' digests: hashed from the blob bytes, not taken from the manifest table.
    papers = os.path.join(scratch, "auf-papers")
    pin = re.search(r"read at commit\s+`([0-9a-f]{7})`", readme, re.S).group(1)
    for fname in ("Embodied_Thermodynamic_Organism.pdf", "LBM_Definition_Declaration.pdf"):
        blob = subprocess.run(["git", "-C", papers, "show", "%s:%s" % (pin, fname)],
                              capture_output=True, check=True).stdout
        sha = hashlib.sha256(blob).hexdigest()
        report("digest:" + fname[:12], sha in rflat,
               "sha256 %s… recomputed over %d bytes, printed in README: %s"
               % (sha[:12], len(blob), sha in rflat))

    # The definition sentences must be verbatim in the pdftotext output of the pinned PDF.
    for fname, frag in (("Embodied_Thermodynamic_Organism.pdf",
                         "the capacity to maintain coherent sovereign cognition across every spatial "
                         "layer the physical system occupies and generates"),
                        ("LBM_Definition_Declaration.pdf",
                         "the full-body electromagnetic field")):
        raw = subprocess.run(["git", "-C", papers, "show", "%s:%s" % (pin, fname)],
                             capture_output=True, check=True).stdout
        txt = subprocess.run(["pdftotext", "-layout", "-", "-"], input=raw,
                             capture_output=True, check=True).stdout.decode("utf-8", "replace")
        pdftxt = " ".join(txt.split())
        report("verbatim:" + fname[:12], frag in pdftxt and frag in rflat,
               "span present in the PDF text: %s, present in README: %s"
               % (frag in pdftxt, frag in rflat))

    # The thermics commit and digest the README prints.
    th = os.path.join(scratch, "thermics-repo")
    tpin = re.search(r"read at commit `([0-9a-f]{12})`", readme).group(1)
    tblob = subprocess.run(["git", "-C", th, "show", "%s:CONDITIONS.md" % tpin],
                           capture_output=True, check=True).stdout
    tsha = hashlib.sha256(tblob).hexdigest()
    size = "{:,}".format(len(tblob))
    pref = re.search(r"CONDITIONS.md`, whose bytes at that commit hash to\s*\n?sha256 prefix `([0-9a-f]+)`", readme, re.S)
    report("thermics-digest", bool(pref) and tsha.startswith(pref.group(1)) and size in rflat,
           "recomputed %s, README prints %s over %s: %s"
           % (tsha[:24], pref.group(1) if pref else "-", size,
              bool(pref) and tsha.startswith(pref.group(1)) and size in rflat))

    # The count of ungraded rows the README states must equal the rows its table prints.
    stated = int(re.search(r"including its (\d+) rows that it states it has not graded", readme).group(1))
    printed = len([l for l in readme.splitlines() if l.lstrip().startswith("|")
                   and "declared, not graded" in l])
    report("not-graded-count", stated == printed,
           "README states %d, its table prints %d" % (stated, printed))

    # Holder counts: the published counts must equal the counts the read wrote.
    asked = {t["domain"] for t in inv["served_titles"]}
    resolved = sum(1 for d in inv["dns"] if d["label"] in asked and d["resolved"])
    total = sum(1 for d in inv["dns"] if d["label"] in asked)
    stated = "%d of %d" % (resolved, total)
    report("domain-count", stated in rflat,
           "README states %r, the read returns %s of %s conventional labels resolving"
           % (stated, resolved, total))
    held = len({(r.get("login") or "").lower() for r in inv["github"] if r["held"]})
    rows = "%d GitHub logins" % held
    report("github-holders", rows in rflat, "%d distinct GitHub logins held; README prints %r"
           % (held, rows))

    # The Space-route row must publish both shapes, as the inventory read them.
    ctrl = [r for r in inv["estate_routes"] if r.get("control")][0]
    want = "%s answered %s unauthenticated and %s authenticated" % (
        ctrl["route"], ctrl["http"], ctrl["auth_http"])
    spaces = [r for r in inv["estate_routes"] if r["host"] != "github.com" and not r.get("control")]
    ifl = flat(invmd)
    shapes = all(("%s asked without a credential %s, with the owner's %s" % (r["route"], r["http"],
                    r["auth_http"])) in ifl for r in spaces)
    report("route-reads", want in ifl and shapes,
           "%d Space routes and the control read published in NAME-INVENTORY.md: %s"
           % (len(spaces), shapes and (want in ifl)))

    # STATUS.md must publish the ask count the Zenodo read recorded, not a typed one.
    asks = "%d ask%s" % (inv["position"]["zenodo"]["attempts"],
                         "" if inv["position"]["zenodo"]["attempts"] == 1 else "s")
    carried = asks in flat(read("STATUS.md"))
    report("zenodo-asks", carried,
           "the deposit read took %s; STATUS.md carries that figure: %s" % (asks, carried))

    # POSITION.md must quote the announcement lead as an exact substring of the fetched page.
    lead = inv["position"]["announcement"]["lead"]
    report("position-quote", lead in pflat,
           "%d-character lead quoted verbatim from the page read" % len(lead))
    bound = inv["position"]["estate_bound"]["sentence"]
    report("position-bound", bound in pflat, "estate bound sentence present: %s" % (bound in pflat))


# One entry per commit the records cite: the clone carrying the cited file, the file, the sentence shape the
# record prints it in, and how many hex digits of the commit the record reproduces. The shapes carry the date and
# the commit count that sit beside each pin, because those are the figures a tip-derived read moves along with it.
PIN_SITES = [
    ("thermics", "thermics-repo", "CONDITIONS.md",
     re.compile(r"read at commit `(?P<sha>[0-9a-f]{12})` \((?P<date>\d{4}-\d{2}-\d{2})\)")),
    ("papers", "auf-papers", "Embodied_Thermodynamic_Organism.pdf",
     re.compile(r"`aevov/auf-papers`, read at commit `(?P<sha>[0-9a-f]{7})`")),
    ("qns", "qns-specification", "README.md",
     re.compile(r"at commit `(?P<sha>[0-9a-f]{7})` \((?P<date>\d{4}-\d{2}-\d{2}), "
                r"(?P<commits>\d+) commits since (?P<first>\d{4}-\d{2}-\d{2})\)")),
]


def ggit(clone, *args):
    return subprocess.run(["git", "-C", clone] + list(args), capture_output=True, check=True).stdout


def writer_of(clone, path):
    """The commit that last wrote one file, asked through `rev-list`.

    `make_record.writer()` reaches the same commit with `git log -1 --format=%H HEAD -- <path>`. Two commands, one
    answer: a cell that re-ran the generator's own command would grade the string the record printed against itself
    wherever both were pointed at the branch head.
    """
    out = ggit(clone, "rev-list", "-1", "HEAD", "--", path).decode().strip()
    if not re.fullmatch(r"[0-9a-f]{40}", out):
        sys.exit("git -C %s rev-list -1 HEAD -- %s printed %r, so this cell has no writer commit to grade against"
                 % (clone, path, out[:40]))
    return out


def obj_day(clone, commit):
    """One commit's UTC day, taken from the committer line of its object rather than from a git format."""
    raw = ggit(clone, "cat-file", "commit", commit).decode("utf-8", "replace")
    line = next((l for l in raw.splitlines() if l.startswith("committer ")), "")
    if not line:
        sys.exit("the commit object for %s carries no committer line, so no day can be read off it" % commit[:12])
    return time.strftime("%Y-%m-%d", time.gmtime(int(line.split()[-2])))


def other_commit(clone, path, writer):
    """A commit reachable from the head that did not write the file, preferring the head itself.

    The fixture for the rows that show a pin is graded by a read and not by a name search. A repository whose every
    commit writes the path, and whose head is therefore the writer, still yields one here: the writer's parent.
    """
    for c in ggit(clone, "rev-list", "HEAD").decode().split():
        if c != writer:
            return c
    sys.exit("%s carries no commit other than the writer of %s, so a retyped pin has no fixture and the pin rows "
             "below would grade nothing" % (clone, path))


def retype(body, rx, **subs):
    """One record with a pin's printed figures replaced, leaving the rest of the sentence untouched."""
    m = rx.search(body)
    if not m:
        return body
    span = m.group(0)
    for key, val in m.groupdict().items():
        span = span.replace(val, subs.get(key, val))
    return body[:m.start()] + span + body[m.end():]


def pin_findings(text, scratch):
    """Each commit route the records print, graded against the commit that wrote the cited file.

    A pin that is neither the writer nor supported by the head at a stamp the record states is a finding, as is a
    date or a commit count that belongs to some other commit. The auf-papers PDF routes are graded against their
    own prose pin too, since a table linking one commit under a sentence naming another is two claims about one read.
    """
    out = []
    body = flat(text)
    pins = {}
    for site, clone_name, path, rx in PIN_SITES:
        clone = os.path.join(scratch, clone_name)
        m = rx.search(body)
        if not m:
            out.append("pin-shape: %s: README.md prints no commit for %s in the shape this cell reads, so the "
                       "citation is ungraded" % (site, path))
            continue
        want = writer_of(clone, path)
        n = len(m.group("sha"))
        pins[site] = (m, want, n)
        if m.group("sha") != want[:n]:
            out.append("osi-pin: %s cites %s at %s, `git rev-list -1 HEAD -- %s` reads %s, so the route names a "
                       "commit that did not write the file" % (site, path, m.group("sha"), path, want[:n]))
        g = m.groupdict()
        if g.get("date") and g["date"] != obj_day(clone, want):
            out.append("pin-date: %s prints %s beside commit %s, whose committer line reads %s, so the date belongs "
                       "to another commit" % (site, g["date"], want[:n], obj_day(clone, want)))
        if g.get("commits") and int(g["commits"]) != int(ggit(clone, "rev-list", "--count", want).decode().strip()):
            out.append("pin-commits: %s prints %s commits since the first commit, and %s reaches %s, so the count is "
                       "read at another commit" % (site, g["commits"], want[:n],
                                                   ggit(clone, "rev-list", "--count", want).decode().strip()))
        if g.get("first") and g["first"] != obj_day(clone, ggit(clone, "rev-list", "--max-parents=0",
                                                                "HEAD").decode().split()[-1]):
            out.append("pin-first: %s prints %s as the repository's first commit day, which the root object is not"
                       % (site, g["first"]))
    if "papers" in pins:
        routes = sorted(set(re.findall(r"github\.com/aevov/auf-papers/blob/([0-9a-f]{7})/", body)))
        stated = pins["papers"][0].group("sha")
        off = [r for r in routes if r != stated]
        if off or not routes:
            out.append("pin-route: the PDF routes carry %s while the sentence above them names %s, so one read is "
                       "published as two commits" % (", ".join(off) or "nothing", stated))
    return out


def pin_cells():
    """The published pins, then the edits that show each comparison is a read rather than a name search.

    Six rows. Three retype a citation to a commit that did not write the file, one moves the date beside a pin, one
    moves the commit count, one changes a PDF route without touching the sentence above it. Each states the condition
    under which it can fire, so a repository whose head is already its writer's commit is named as out of that row's
    scope rather than reported as a pass it did not grade.
    """
    scratch = os.environ.get("OPENSI_SCRATCH", os.path.dirname(HERE))
    readme = read("README.md")
    real = pin_findings(readme, scratch)
    report("pins:published", not real,
           "%d cited commits each read as the commit that wrote their file" % len(PIN_SITES) if not real
           else "; ".join(real))

    body = flat(readme)
    differing = []
    heads = {}
    for site, clone_name, path, rx in PIN_SITES:
        clone = os.path.join(scratch, clone_name)
        want = writer_of(clone, path)
        head = ggit(clone, "rev-parse", "HEAD").decode().strip()
        other = other_commit(clone, path, want)
        m = rx.search(body)
        if not m:
            continue
        n = len(m.group("sha"))
        heads[site] = (head[:n], path)
        if head[:n] != want[:n]:
            differing.append(site)

        found = [f for f in pin_findings(retype(body, rx, sha=head[:n]), scratch) if site in f]
        if site in differing:
            report("refuses:pin-head:%s" % site, bool(found),
                   "retyped to the head, which is not the writer, and the cell names it" if found
                   else "retyped to the head %s and the cell reported nothing" % head[:n])
        else:
            print("scope | pin-head:%s is not graded: the head is that file's writer commit at this read, so a "
                  "head-derived route and a writer-derived one name one commit" % site)

        found = [f for f in pin_findings(retype(body, rx, sha=other[:n]), scratch) if site in f]
        report("refuses:pin-other:%s" % site, bool(found),
               "retyped to %s, a commit that did not write %s, and the cell names it" % (other[:n], path) if found
               else "retyped to %s and the cell reported nothing" % other[:n])

        if m.groupdict().get("date"):
            wrong, want_day = obj_day(clone, other), obj_day(clone, want)
            found = [f for f in pin_findings(retype(body, rx, date=wrong), scratch) if site in f]
            if wrong != want_day:
                report("refuses:pin-date:%s" % site, bool(found),
                       "the date moved to %s, the cell named it" % wrong if found
                       else "the date moved to %s and the cell reported nothing" % wrong)
            else:
                print("scope | pin-date:%s is not graded: %s and %s fall on the same UTC day (%s), so no date edit "
                      "separates them at this read" % (site, head[:n], want[:n], want_day))

        if m.groupdict().get("commits"):
            wrong = str(int(ggit(clone, "rev-list", "--count", other).decode().strip()))
            at_pin = str(int(ggit(clone, "rev-list", "--count", want).decode().strip()))
            found = [f for f in pin_findings(retype(body, rx, commits=wrong), scratch) if site in f]
            if wrong != at_pin:
                report("refuses:pin-count:%s" % site, bool(found),
                       "the count moved to %s, the cell named it" % wrong if found
                       else "the count moved to %s and the cell reported nothing" % wrong)
            else:
                print("scope | pin-count:%s is not graded: %s and %s reach the same commit count (%s)"
                      % (site, head[:n], want[:n], at_pin))

    stated = rx_sha(body, r"github\.com/aevov/auf-papers/blob/([0-9a-f]{7})/")
    pdfs = os.path.join(scratch, "auf-papers"), "Embodied_Thermodynamic_Organism.pdf"
    other = other_commit(pdfs[0], pdfs[1], writer_of(*pdfs))
    moved = body.replace("blob/%s/" % stated, "blob/%s/" % other[:7], 1)
    found = [f for f in pin_findings(moved, scratch) if "pin-route" in f]
    report("refuses:pin-route", bool(found),
           "one PDF route retyped to %s under a sentence naming %s, and the cell named the split"
           % (other[:7], stated) if found else "a route moved off the stated pin and the cell reported nothing")

    tree = temp_tree()
    base = open(os.path.join(HERE, "name-inventory.json"), encoding="utf-8").read()
    try:
        build_reads_head(tree)
        rc, out = build(tree, base)
        if rc:
            last = (out.strip().splitlines() or ["no output"])[-1]
            stopped = [s for s in differing if heads[s][0] in last]
            report("refuses:generator-reads-head", bool(stopped),
               "the patched build stopped at %s and printed the head commit it derived (%s) instead of publishing "
               "a route to it" % (", ".join("%s over %s" % (s, heads[s][1]) for s in stopped),
                                  heads[stopped[0]][0]) if stopped
               else "the patched generator exited %d without naming a head commit it derived: %s"
                    % (rc, last[:130]))
        else:
            rebuilt = open(os.path.join(tree, "README.md"), encoding="utf-8").read()
            named = sorted({f.split(":")[1].strip().split()[0]
                            for f in pin_findings(rebuilt, scratch) if f.startswith(("osi-pin:", "pin-date:",
                                                                                    "pin-commits:"))})
            report("refuses:generator-reads-head", named == sorted(differing),
                   "the patched build re-pinned %s, the %d sites whose head is not the writer, and the cell named "
                   "each" % (", ".join(named), len(differing)) if named == sorted(differing)
                   else "the patched build named %s where the sites whose head differs from its writer are %s"
                        % (", ".join(named) or "nothing", ", ".join(sorted(differing))))
    finally:
        shutil.rmtree(tree, ignore_errors=True)


def rx_sha(body, pattern):
    """The one commit id a pattern selects, refusing a shape that reads none or reads several."""
    got = sorted(set(re.findall(pattern, body)))
    if len(got) != 1:
        sys.exit("the pattern %r reads %s in README.md, so the route pin has no single value to grade"
                 % (pattern, ", ".join(got) or "nothing"))
    return got[0]


def build_reads_head(tree):
    """Point the generator's writer read at the branch head, which is the defect this unit repairs."""
    src = os.path.join(tree, "make_record.py")
    with open(src, encoding="utf-8") as fh:
        text = fh.read()
    old = 'git(repo_dir, "log", "-1", "--format=%H", "HEAD", "--", path)'
    if text.count(old) != 1:
        sys.exit("the generator in %s carries the writer read %d times, so the injected head read names nothing "
                 "specific" % (src, text.count(old)))
    with open(src, "w", encoding="utf-8") as fh:
        fh.write(text.replace(old, 'git(repo_dir, "rev-parse", "HEAD")'))


def row_route(url):
    """The route a published row's link points at, which is the surface that row claims to be a read of."""
    m = re.match(r"https://huggingface\.co/(spaces|datasets|models)/([^/]+/[^/]+)", url)
    if m:
        return "%s/%s" % (m.group(1), m.group(2))
    m = re.match(r"https://github\.com/([^/]+/[^/]+)", url)
    return m.group(1) if m else url


def map_rows_read(text):
    """The register's tables read back out of the published bytes, keyed by the route each row links to."""
    out = {}
    for line, in_fence in zip(text.splitlines(), fence_mask(text)):
        if in_fence or not line.startswith("|"):
            continue
        cells = [c.strip() for c in re.split(r"(?<!\\)\|", line)[1:-1]]
        m = re.match(r"\[([^\]]+)\]\(([^)]+)\)$", cells[0]) if cells else None
        if m:
            out[row_route(m.group(2))] = {"label": m.group(1), "cells": cells[1:]}
    return out


def expected_cells(row):
    """What each column of one row has to print, derived from the read's fields rather than from the file."""
    def cell(hits, http, label):
        return str(hits) if hits is not None else "%s (%s)" % (label, http)

    card = cell(row["card_hits"], row["card_http"], "no card")
    # A row whose card did not answer 200 has no byte count to print, so the emitter prints a dash there.
    size = "{:,}".format(row["card_bytes"]) if row.get("card_bytes") else "-"
    if row["kind"] == "Space":
        return [card, cell(row["page_hits"], row["page_http"], "no page"),
                cell(row["served_hits"], row["served_http"], "no answer"), size]
    if row["kind"] == "GitHub record":
        return [row.get("card_ref") or "", card, size]
    return [card, size]


def map_cells():
    """Grade the placement register against the estate_map read, from the published side.

    A generated file proves only that the generator is deterministic. These cells read ESTATE-MAP.md back and
    compare it to the inventory row by row, so a figure typed over in the editor, a row deleted from a table, and
    a total that stopped adding up are each refused rather than published.
    """
    import json
    inv = json.load(open(os.path.join(HERE, "name-inventory.json"), encoding="utf-8"))
    em = inv.get("estate_map") or {}
    if not os.path.isfile(os.path.join(HERE, "ESTATE-MAP.md")):
        report("map:row-set", False, "ESTATE-MAP.md is absent, so the register README.md links does not exist")
        return
    if not em.get("rows"):
        report("map:row-set", False, "name-inventory.json carries no estate_map rows; run inventory.py")
        return
    text, tflat = read("ESTATE-MAP.md"), flat(read("ESTATE-MAP.md"))
    pub, rows = map_rows_read(text), {r["route"]: r for r in em["rows"]}
    missing, extra = sorted(set(rows) - set(pub)), sorted(set(pub) - set(rows))
    report("map:row-set", not missing and not extra,
           "%d routes in the read, %d rows in the register" % (len(rows), len(pub)) if not missing and not extra
           else "read but unpublished: %s | published but unread: %s"
                % (", ".join(missing[:4]) or "none", ", ".join(extra[:4]) or "none"))
    wrong = []
    for route, row in sorted(rows.items()):
        got = pub.get(route, {}).get("cells")
        if got is not None and got != expected_cells(row):
            wrong.append("%s prints %s against the read's %s" % (route, got, expected_cells(row)))
    report("map:row-counts", not wrong,
           "every column of %d rows equals the read" % len(rows) if not wrong else "; ".join(wrong[:3]))
    spaces = [r for r in em["rows"] if r["kind"] == "Space"]
    carry, total = len([r for r in em["rows"] if r["card_hits"]]), len(em["rows"])
    zero = len([r for r in em["rows"] if r["card_hits"] == 0])
    wants = ["%d of %d surfaces carry the name on their card" % (carry, total),
             "%d of the %d Spaces carry it on their index page" % (len([r for r in spaces if r["page_hits"]]),
                                                                   len(spaces)),
             "The cards that do not carry it are %d of %d" % (zero, total)]
    absent = [w for w in wants if w not in tflat]
    report("map:summary", not absent, "the three summary figures match the rows" if not absent
           else "not published as read: %s" % "; ".join(absent))
    labels = {"Space": "Spaces", "GitHub record": "GitHub records", "Dataset": "Datasets"}

    def kind_phrase(kind):
        subset = [r for r in em["rows"] if r["kind"] == kind]
        return "%s: %d read, %d carrying, %d at zero, %d unreadable" % (
            labels[kind], len(subset), len([r for r in subset if r["card_hits"]]),
            len([r for r in subset if r["card_hits"] == 0]),
            len([r for r in subset if r["card_hits"] is None]))

    phrase = "; ".join(kind_phrase(k) for k in ("Space", "GitHub record", "Dataset")
                       if any(r["kind"] == k for r in em["rows"]))
    report("map:by-kind", phrase in tflat, "per-kind counts published as the rows add up" if phrase in tflat
           else "the by-kind sentence disagrees with the tables")
    # Each name is a backticked route, so the list is harvested token by token: a route can carry a period
    # (aevov/wakanda-tech-3.0) and a capture that stops at the first one reads a truncated name. The sentence has
    # two published shapes, and the cell asks for the one the read produced, so a file that kept the old list
    # after the gaps closed fails here rather than passing on a number that still prints.
    m_list = re.search(r"The cards that do not carry it are (\d+) of (\d+): "
                       r"((?:`[^`]+`)(?:, ?`[^`]+`)*)\.", tflat)
    m_none = re.search(r"The cards that do not carry it are (\d+) of (\d+), %s\." % re.escape(NO_GAP_PHRASE),
                       tflat)
    m = m_list or m_none
    stated_zero = int(m.group(1)) if m else None
    stated_total = int(m.group(2)) if m else None
    published_gaps = sorted(set(re.findall(r"`([^`]+)`", m_list.group(3)))) if m_list else []
    want_gaps = sorted(r["route"] for r in em["rows"] if r["card_hits"] == 0)
    keep = KEEP_GAP_PHRASE if want_gaps else KEEP_NONE_PHRASE
    if want_gaps:
        ok = bool(m_list) and published_gaps == want_gaps and stated_zero == len(want_gaps) and keep in tflat
        detail = ("%d zero rows named, matching the tables, with the stated count" % len(want_gaps) if ok
                  else "named %s against %d in the tables (%s), stated count %s, policy sentence present %s"
                       % (published_gaps[:4], len(want_gaps), stated_zero, len(want_gaps), keep in tflat))
    else:
        ok = bool(m_none) and stated_zero == 0 and stated_total == len(em["rows"]) and keep in tflat
        detail = ("no row is at zero, the file states that, and the count reads 0 of %d" % len(em["rows"]) if ok
                  else "the read has no zero row but the file does not state it: matched %s, count %s of %s over "
                       "%d rows, no-gap sentence present %s"
                       % ("list" if m_list else ("clause" if m_none else "neither"), stated_zero, stated_total,
                          len(em["rows"]), keep in tflat))
    report("map:gaps", ok, detail)
    ctl, pos = em["control"], em["positive"]
    reads = (ctl["route"] in tflat and str(ctl["http"]) in tflat and pos in tflat
             and str(em["positive_hits"]) in tflat)
    held = ctl["http"] != 200 and bool(em["positive_hits"])
    report("map:controls", reads and held,
           "control %s answered %s, positive %s counted %s, both published"
           % (ctl["route"], ctl["http"], pos, em["positive_hits"]) if reads and held
           else "a control is missing from the file or fails: control http %s, positive hits %s, published %s"
                % (ctl["http"], em["positive_hits"], reads))
    index = ["%s bytes" % "{:,}".format(em["index_bytes"]), "%s routes" % em["index_routes"],
             em["index_url"], em["read_at"]]
    report("map:index-read", all(n in tflat for n in index),
           "the index read is dated, sized and routed in the file" if all(n in tflat for n in index)
           else "index read figures absent: %s" % [n for n in index if n not in tflat])
    bounds = ["general, commercial and political use of the words by other parties is not contested here",
              "No count of pages beyond the index page", "No ranking of the surfaces"]
    report("map:bounds", all(b in tflat for b in bounds),
           "the register states the three bounds it does not claim" if all(b in tflat for b in bounds)
           else "bound absent: %s" % [b[:34] for b in bounds if b not in tflat])
    cmd = "grep -oiE 'open[ -]?si'"
    in_code = any(cmd in l for l, f in zip(text.splitlines(), fence_mask(text)) if f)
    # The published GitHub route has to name a branch the read resolved. HEAD was measured serving a pre-push
    # card, so a recipe built on it can count zero on a surface that carries the name.
    branches = sorted({r["card_ref"] for r in em["rows"] if r["kind"] == "GitHub record" and r.get("card_ref")})
    gh_rows = [r for r in em["rows"] if r["kind"] == "GitHub record"]
    ok_ref = (bool(branches) and len(branches) == len({r.get("card_ref") or "" for r in gh_rows})
              and all(b in tflat for b in branches)
              and "<repo>/<branch>/README.md" in tflat and "/HEAD/README.md" not in text)
    recipe = in_code and "tr '\\n' ' '" in tflat and "--live-map" in tflat
    report("map:readback", recipe and ok_ref,
           "the published command counts the same pattern, flattens newlines and names the %d branches the read "
           "resolved (%s)" % (len(branches), ", ".join(branches)) if recipe and ok_ref
           else "the read-back recipe does not reproduce the rule or the route: branches read %s, HEAD published "
                "%s, pattern and live cell present %s"
                % (branches, "/HEAD/README.md" in text, recipe))


def _map(d):
    """The estate_map section, refusing to edit an inventory that carries none."""
    em = d.get("estate_map")
    if not em or not em.get("rows"):
        raise LookupError("the committed inventory carries no estate_map rows to edit")
    return em


def _alt_stamp(stamp):
    """A second clock reading on the stamp's own day, guaranteed to differ from the value it replaces.

    The register's age bound means a sensitivity edit has to stay inside the published window, so this moves the
    time of day rather than the day. The day bounds are graded by `read_age_cells` and the refusal rows.
    """
    return stamp[:11] + ("04:05:06Z" if stamp[11:] != "04:05:06Z" else "03:04:05Z")


def _day(iso, days):
    """One date read off another, so no cell pins a calendar day the instrument could move."""
    return (datetime.date.fromisoformat(iso) + datetime.timedelta(days=days)).isoformat()


def _today():
    return time.strftime("%Y-%m-%d", time.gmtime())


def _set_window(tree, days):
    """Rewrite the freshness window in the copied generator so the age bound is reachable on any build date.

    A stamp old enough to sit outside a one-day window also sits before the designation during the first days after
    it, so editing the read alone reaches the other bound and this row would report a refusal it did not grade.
    Editing the window in the throwaway copy keeps the committed record untouched and still runs the guard in the
    build path, which is where a stale read would otherwise reach a reader.
    """
    path = os.path.join(tree, "make_record.py")
    src = open(path, encoding="utf-8").read()
    new, hits = re.subn(r"^READ_FRESH_DAYS = \d+$", "READ_FRESH_DAYS = %d" % days, src, count=1, flags=re.M)
    if hits != 1:
        raise LookupError("the copied generator carries no READ_FRESH_DAYS line to edit")
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(new)


def _row_with(d, field, value, kind=None):
    for r in sorted(_map(d)["rows"], key=lambda x: x["route"]):
        if r.get(field) == value and (kind is None or r["kind"] == kind):
            return r
    raise LookupError("no %s row prints %s == %r" % (kind or "surface", field, value))


def _row_at(d, kind=None):
    """The first row of a kind in route order, so a sensitivity edit needs a row to pick, not a value to match.

    A selector keyed on an existing zero row asks nothing of a read that has no zero row, which is the state the
    register reaches once every surface carries the placement. These edits make a zero instead of finding one, so
    the row that names a gap is graded in the state the record is actually published in.
    """
    for r in sorted(_map(d)["rows"], key=lambda x: x["route"]):
        if (kind is None or r["kind"] == kind) and r["route"] != OWN_ROUTE:
            return r
    raise LookupError("the read carries no %s row besides %s" % (kind or "surface", OWN_ROUTE))


def _drop_row(d, pick):
    """Delete one named row from the read, so the test asks whether the register notices a surface is gone."""
    em = _map(d)
    victim = pick(em)
    em["rows"] = [r for r in em["rows"] if r["route"] != victim]
    return victim


CENSUS_CLONE = "physics-of-intelligence"
CENSUS_SECTION = "## The conditions counted across published systems"


def _census(d):
    """The census read, refusing to grade an inventory that carries none."""
    cen = d.get("census")
    if not cen or not cen.get("third_cells"):
        raise LookupError("the committed inventory carries no census read to grade")
    return cen


def census_recount(blob):
    """Every figure the records print, recounted from the dossier bytes rather than from the inventory.

    The block is the machine-readable half of the record: one `ART` line per artefact carrying the class the census
    assigned it, one `COND` line per artefact and condition carrying that cell's verdict, and one `SUMMARY` line
    carrying the grid's totals. This function re-derives the counts from those lines, so a published figure is
    graded against a count of rows and not against the count the inventory happened to store.
    """
    text = blob.decode("utf-8", "replace")
    m = re.search(r"```census\n(.*?)\n```", text, re.S)
    if not m:
        raise LookupError("the dossier bytes at the recorded pin carry no fenced census block")
    block = m.group(1)
    arts = re.findall(r"^ART party=(.*?) class=(.*?) artefact=(.*?) route=(\S+)", block, re.M)
    cells = re.findall(r"^COND party=(.*?) artefact=(.*?) cond=(\S+) verdict=(\S+)", block, re.M)
    summary = re.search(r"^SUMMARY artefacts=(\d+) parties=(\d+) cells=(\d+) none=(\d+) present=(\d+) "
                        r"stated=(\d+)$", block, re.M)
    if not arts or not cells or not summary:
        raise LookupError("the block parses to %d ART lines, %d COND lines and %s SUMMARY line"
                          % (len(arts), len(cells), "one" if summary else "no"))
    own = [(p, a) for p, c, a, _ in arts if c == "own record"]
    third = [(p, a) for p, c, a, _ in arts if c != "own record"]
    tset, oset = set(third), set(own)
    tcells = [c for c in cells if (c[0], c[1]) in tset]
    ocells = [c for c in cells if (c[0], c[1]) in oset]
    conds = sorted({c[2] for c in cells})

    def count(rows, cond=None, verdict=None):
        return len([r for r in rows if (cond is None or r[2] == cond) and (verdict is None or r[3] == verdict)])

    return {
        "sha": hashlib.sha256(blob).hexdigest(), "bytes": len(blob),
        "rows": len([l for l in block.splitlines() if l.strip()]),
        "conditions": conds, "artefacts": len(arts), "cells": len(cells),
        "parties": len({p for p, _, _, _ in arts}),
        "third_artefacts": len(third), "third_parties": len({p for p, _ in third}),
        "third_cells": len(tcells),
        "third_present": count(tcells, verdict="present"), "third_none": count(tcells, verdict="none"),
        "third_stated": count(tcells, verdict="stated"),
        "own_present": count(ocells, verdict="present"), "own_none": count(ocells, verdict="none"),
        "own_stated": count(ocells, verdict="stated"),
        # The census's acceptance-side control: the estate's own rows, counted the same way as every other party's.
        "own_artefacts": len(own),
        "per_condition": {k: (count(tcells, cond=k, verdict="stated"), count(tcells, cond=k, verdict="present"),
                              count(tcells, cond=k, verdict="none")) for k in conds},
        "summary": dict(zip(("artefacts", "parties", "cells", "none", "present", "stated"), summary.groups())),
        "bounds": re.findall(r'bound="((?:[^"\\]|\\.)*)"', block),
    }


def census_cells():
    """Grade the census figures in both records against a recount of the dossier bytes at the cited commit."""
    import json
    cen = json.load(open(os.path.join(HERE, "name-inventory.json"), encoding="utf-8")).get("census") or {}
    readme = read("README.md")
    if not cen:
        report("census:dossier-pin", False, "the committed inventory carries no census section: run inventory.py")
        return
    clone = os.path.join(os.environ.get("OPENSI_SCRATCH", os.path.dirname(HERE)), CENSUS_CLONE)
    shown = subprocess.run(["git", "-C", clone, "show", "%s:%s" % (cen["pin"], cen["path"])],
                           capture_output=True)
    if shown.returncode:
        report("census:dossier-pin", False, "git show of %s at %s over %s failed: %s"
               % (cen["path"], cen["short"], CENSUS_CLONE, shown.stderr.decode("utf-8", "replace")[:90]))
        return
    try:
        rc = census_recount(shown.stdout)
    except LookupError as exc:
        report("census:dossier-pin", False, "%s" % exc)
        return
    tip = subprocess.run(["git", "-C", clone, "log", "-1", "--format=%H", "--", cen["path"]],
                         capture_output=True, text=True).stdout.strip()
    rflat = flat(readme)
    ok = tip == cen["pin"] and cen["short"] in rflat and "blob/%s/" % cen["short"] in readme
    report("census:dossier-pin", ok,
           "the pin the records cite is the commit that last wrote the dossier, and README prints it" if ok
           else "the dossier's last-writing commit reads %s, the records cite %s, printed in README: %s"
                % (tip[:12], cen["short"], cen["short"] in rflat))
    digs = ["as %s bytes hashing to sha256 prefix `%s`" % ("{:,}".format(rc["bytes"]), rc["sha"][:16]),
            "%d machine-readable rows" % rc["rows"]]
    absent = [d for d in digs if d not in rflat]
    report("census:dossier-digest", not absent and rc["bytes"] == cen["bytes"] and rc["rows"] == cen["block_lines"],
           "README prints the recount: %d bytes, %s, %d block rows" % (rc["bytes"], rc["sha"][:16], rc["rows"])
           if not absent
           else "the bytes at the pin do not give what the records print: recount %s / %s / %d rows, read %s / %s "
                "/ %s rows, absent from README %s"
                % (rc["bytes"], rc["sha"][:16], rc["rows"], cen["bytes"], cen["sha16"], cen["block_lines"], absent))
    s = rc["summary"]
    agree = (int(s["artefacts"]) == rc["artefacts"] and int(s["parties"]) == rc["parties"]
             and int(s["cells"]) == rc["cells"]
             and int(s["none"]) == rc["third_none"] + rc["own_none"]
             and int(s["present"]) == rc["third_present"] + rc["own_present"]
             and int(s["stated"]) == rc["own_stated"])
    report("census:summary-line", agree,
           "the dossier's own SUMMARY row repeats the recount: %s artefacts, %s cells, %s present, %s stated"
           % (s["artefacts"], s["cells"], s["present"], s["stated"]) if agree
           else "SUMMARY reads %s against a recount of %d artefacts, %d cells, %d present, %d stated"
                % (s, rc["artefacts"], rc["cells"], rc["third_present"] + rc["own_present"], rc["own_stated"]))
    table = {k: "%s %s %s" % (st, pr, no) for k, st, pr, no in
             re.findall(r"^\| (C-\d|SEC-\d) \| (\d+) \| (\d+) \| (\d+) \|$", readme, re.M)}
    wrong = []
    for k in rc["conditions"]:
        row = table.get(k)
        want = "%d %d %d" % rc["per_condition"][k]
        if row is None or " ".join(row.split()) != want:
            wrong.append("%s prints %s, the recount gives %s" % (k, row or "no row", want))
    report("census:per-condition", len(table) == len(rc["conditions"]) and not wrong,
           "%d condition rows match the recount" % len(rc["conditions"]) if not wrong
           else "; ".join(wrong[:3]))
    phrases = [
        "%d third-party artefacts over %d named parties are graded on %d cells, and %d of them state a condition"
        % (rc["third_artefacts"], rc["third_parties"], rc["third_cells"], rc["third_stated"]),
        "%d cells are graded `present`" % rc["third_present"],
        "%d are graded `none`" % rc["third_none"],
        "The %d `stated` cells in that grid belong to" % rc["own_stated"],
        ", ".join("%s in %d" % (k, rc["per_condition"][k][1]) for k in rc["conditions"]),
    ]
    missing = [p for p in phrases if p not in rflat]
    report("census:readme-phrases", not missing,
           "%d derived phrases printed as recounted" % len(phrases) if not missing
           else "README does not carry: %s" % "; ".join(p[:58] for p in missing))
    sect = re.search(CENSUS_SECTION + r"[^\n]*\n(.*?)(?:\n## |\Z)", read("DESIGNATION.md"), re.S)
    if not sect:
        report("census:designation-phrases", False, "DESIGNATION.md carries no section titled %r" % CENSUS_SECTION)
        report("census:designation-quotes", False, "no census section to read the quotations from")
        return
    dflat = flat(sect.group(1))
    missing = [p for p in phrases if p not in dflat]
    report("census:designation-phrases", not missing,
           "the hand-written record repeats all %d derived figures as the recount gives them" % len(phrases)
           if not missing else "DESIGNATION.md is stale against the block: %s" % "; ".join(p[:58] for p in missing))
    quoted = [q for q in re.findall(r'"([^"]+)"', sect.group(1)) if len(q) >= 12]
    bounds = " ".join(rc["bounds"])
    stray = [q for q in quoted if " ".join(q.split()) not in bounds]
    report("census:designation-quotes", bool(quoted) and not stray,
           "%d quoted spans each appear as a bound= value in the block" % len(quoted) if quoted and not stray
           else "quotation with no matching row in the block: %s" % (stray or "none harvested"))


def read_age_cells():
    """Grade each bound on a read stamp at its edge, in the function and in the build.

    The dates come from `make_record`'s own constants: the frozen designation day and the published freshness
    window. A row here therefore moves when either constant moves, instead of passing against a day the
    instrument no longer uses.
    """
    sys.path.insert(0, HERE)
    import json
    import make_record as mr
    des, fresh = mr.DESIGNATED_ISO, mr.READ_FRESH_DAYS

    for name, stamp, today in (
            ("read-before-designation", _day(des, -1), des),
            ("read-stale-beyond-window", des, _day(des, fresh + 1)),
            ("read-stamped-after-build", _day(des, 1), des)):
        try:
            age = mr.read_age("name inventory", stamp, today)
        except SystemExit as exc:
            report("refuses:" + name, True, "stamp %s against build %s: %s"
                   % (stamp, today, str(exc).strip()[:112]))
            continue
        report("refuses:" + name, False,
               "the bound returned %s for stamp %s against build %s, so a record could publish that read"
               % (age, stamp, today))

    for name, stamp, today in (
            ("read-on-build-day", des, des),
            ("read-at-window-edge", des, _day(des, fresh))):
        try:
            age = mr.read_age("name inventory", stamp, today)
        except SystemExit as exc:
            report("accepts:" + name, False, "refused a read inside the window: %s" % str(exc).strip()[:112])
            continue
        report("accepts:" + name, True, "stamp %s against build %s reads as %d day(s) old against a window of %d"
               % (stamp, today, age, fresh))

    tree = temp_tree()
    base = open(os.path.join(HERE, "name-inventory.json"), encoding="utf-8").read()
    try:
        _set_window(tree, 0)
        for name, edit, needle in (
                ("build-stale-inventory-read", lambda d: d.__setitem__("read_at", _day(_today(), -1) + "T12:00:00Z"),
                 "before this build on"),
                ("build-stale-register-read", lambda d: _map(d).update(read_at=_day(_today(), -1) + "T12:00:00Z"),
                 "before this build on"),
                ("build-same-day-read", lambda d: d.__setitem__("read_at", _today() + "T00:00:01Z"), None)):
            inv = json.loads(base)
            edit(inv)
            rc, out = build(tree, json.dumps(inv))
            last = out.strip().splitlines()[-1][:120] if out.strip() else "no output"
            if needle is None:
                report("builds:" + name, rc == 0, "rc %d with a 0-day window: %s" % (rc, last))
                continue
            report("refuses:" + name, rc != 0 and needle in out,
                   "rc %d: %s" % (rc, last) if rc != 0 and needle in out
                   else "the build did not refuse on the window bound (rc %d): %s" % (rc, last))
    finally:
        shutil.rmtree(tree, ignore_errors=True)

    sf = flat(read("STATUS.md"))
    for name, needle in (
            ("status:freeze-designation-day", "The designation day %s stays fixed" % des),
            ("status:before-bound", "earlier than %s describes a period before the name was directed" % des),
            ("status:after-bound", "later than the build's own UTC date"),
            ("status:window-bound", "older than %d day" % fresh)):
        report(name, needle in sf,
               "STATUS.md carries the bound in its own words" if needle in sf
               else "STATUS.md does not state the bound %r that the build enforces" % needle)


def mutation_cells():
    import json
    sys.path.insert(0, HERE)
    import make_record as mr
    tree = temp_tree()
    base = open(os.path.join(HERE, "name-inventory.json"), encoding="utf-8").read()
    cells = [
        # Each of these three names the refusal it expects, since a build that stops for an unrelated reason would
        # otherwise look like the date bound working.
        ("read-before-designation", lambda d: d.__setitem__(
            "read_at", _day(mr.DESIGNATED_ISO, -1) + "T12:00:00Z"), "before the designation date"),
        ("read-stamped-after-build", lambda d: d.__setitem__(
            "read_at", _day(_today(), 2) + "T12:00:00Z"), "later than this build"),
        ("map-read-before-designation", lambda d: _map(d).update(
            read_at=_day(mr.DESIGNATED_ISO, -1) + "T12:00:00Z"), "placement register read"),
        ("no-estate-account", lambda d: d["estate_account"].update(created="", display="")),
        ("no-quoted-title", lambda d: [t.update(title="") for t in d["served_titles"]
                                       if t["domain"] == "opensi.net"]),
        ("no-announcement-lead", lambda d: d["position"]["announcement"].update(lead="")),
        ("no-estate-bound", lambda d: d["position"]["estate_bound"].update(sentence="")),
        ("no-zenodo-doi", lambda d: d["position"]["zenodo"].update(doi="")),
        ("no-resolver-read", lambda d: d.pop("resolver")),
        ("all-domains-freed", lambda d: [x.update(resolved=False, addrs=[]) for x in d["dns"]]),
        ("no-auth-route-read", lambda d: [r.update(auth_http=None) for r in d["estate_routes"]
                                          if r["host"] != "github.com"]),
        ("foreign-route-held", lambda d: [r.update(auth_http=200, http=200) for r in d["estate_routes"]
                                         if r["route"] == "spaces/wpwakanda/open-si"]),
        ("control-answered", lambda d: [r.update(auth_http=200) for r in d["estate_routes"]
                                        if r.get("control")]),
        ("no-control-route", lambda d: d.__setitem__(
            "estate_routes", [r for r in d["estate_routes"] if not r.get("control")])),
        # The register's own guards: a read that cannot separate a surface from nothing must stop the build.
        ("map-index-refused", lambda d: _map(d).update(index_http=503, index_bytes=12)),
        ("map-control-answered", lambda d: _map(d)["control"].update(http=200)),
        ("map-positive-zero", lambda d: _map(d).update(positive_hits=0)),
        ("map-own-row-dropped", lambda d: _drop_row(d, lambda em: "aevov/opensi")),
        ("map-listed-space-dropped", lambda d: _drop_row(
            d, lambda em: sorted(set(em.get("listing_spaces") or []) & {r["route"] for r in em["rows"]})[0])),
        # A card read that went through HEAD can return bytes from before the last push, so those counts are not
        # publishable as a placement register. The row rewrites every GitHub card route to that ref.
        ("map-github-ref-head", lambda d: [r.update(card_ref="HEAD") for r in _map(d)["rows"]
                                           if r["kind"] == "GitHub record"]),
        ("map-github-ref-unresolved", lambda d: [r.update(card_ref="") for r in _map(d)["rows"]
                                                 if r["kind"] == "GitHub record"]),
        # The census section publishes a zero as its headline figure, so the build has to refuse a read where the
        # rows no longer give that zero, and refuse a block whose rows do not add up to a grid.
        ("census-a-cell-states", lambda d: _census(d).update(
            third_stated=2, third_present=_census(d)["third_present"] - 2)),
        ("census-no-read", lambda d: d["census"].update(third_cells=0)),
        ("census-conditions-disagree", lambda d: _census(d).update(conditions=["C-1", "C-2"])),
        ("census-not-a-full-grid", lambda d: _census(d).update(cells=_census(d)["cells"] + 8)),
        ("census-verdicts-uncounted", lambda d: _census(d).update(third_none=_census(d)["third_none"] - 40)),
        ("census-own-rows-gone", lambda d: _census(d).update(own_stated=0, own_present=0)),
        ("census-pin-blank", lambda d: _census(d).update(short="")),
    ]
    try:
        for cell in cells:
            name, edit, needle = cell[0], cell[1], (cell[2] if len(cell) > 2 else None)
            inv = json.loads(base)
            try:
                edit(inv)
            except LookupError as exc:
                report("refuses:" + name, False, "%s" % exc)
                continue
            rc, out = build(tree, json.dumps(inv))
            ok = rc != 0 and (needle is None or needle in out)
            detail = out.strip().splitlines()[-1][:130] if out.strip() else "no output"
            report("refuses:" + name, ok,
                   "rc %d, %s" % (rc, detail) if ok
                   else "rc %d, %s: the build did not stop for the stated reason" % (rc, detail)
                   if rc != 0 else "the build completed, so the published row would survive a missing read")
    finally:
        shutil.rmtree(tree, ignore_errors=True)


def sensitivity_cells():
    """The rebuild must change when a graded read changes, even where no guard fires."""
    import json
    tree = temp_tree()
    base = open(os.path.join(HERE, "name-inventory.json"), encoding="utf-8").read()
    cells = [
        ("one-domain-freed", lambda d: [x.update(resolved=False, addrs=[]) for x in d["dns"]
                                        if x["label"] == "opensi.com"]),
        ("laws-card-moved", lambda d: [h.update(resolved=True, addrs=["1.2.3.4"]) for h in
                                      d["resolver"]["hosts"] if h["host"] == "qns.cr8os.cloud"]),
        ("root-delegated", lambda d: [r.update(delegated=True, ns=["a.gtld.example."]) for r in d["root"]
                              if r["tld"] == "quantum"]),
        ("holder-added", lambda d: d["github"].append({"name": "opensi-new", "login": "OpenSI-New",
                                                       "held": True, "type": "Organization",
                                                       "created": "2026-12-13", "repos": 0,
                                                       "repo_names": [], "display": "", "bio": "",
                                                       "last_push": "", "status": 200})),
        # The record states which Space route serves its pages, so the sentence has to move when that ask moves.
        # Graded against a route shaped as absent rather than a typed number, since the published counts come from
        # the same rows.
        ("space-route-absent", lambda d: [r.update(auth_http=404, http=401, taken=False) for r in d["estate_routes"]
                                         if r["route"] == "spaces/wpwakanda/opensi"]),
        # Each register figure has to move when the read behind it moves, or the row is prose about a number.
        # The card edit manufactures a zero row rather than finding one: at full coverage the named-gap branch is
        # only reachable by making a gap, and that is the branch which has to stay graded.
        ("map-card-hit-moved", lambda d: _row_at(d, "GitHub record").update(card_hits=0)),
        ("map-page-hit-moved", lambda d: _row_at(d, "Space").update(page_hits=0)),
        ("map-served-hit-moved", lambda d: _row_at(d, "Space").update(served_hits=0)),
        ("map-card-bytes-moved", lambda d: _row_at(d).update(card_bytes=999999)),
        ("map-index-bytes-moved", lambda d: _map(d).update(index_bytes=_map(d)["index_bytes"] + 7)),
        ("map-read-date-moved", lambda d: _map(d).update(read_at=_alt_stamp(_map(d)["read_at"]))),
        ("map-github-row-dropped", lambda d: _drop_row(
            d, lambda em: sorted(r["route"] for r in em["rows"] if r["kind"] == "GitHub record")[0])),
        # One record's branch renamed: the Branch column and the by-branch sentence both have to move.
        ("map-branch-renamed", lambda d: _row_with(d, "card_ref", "main", "GitHub record").update(card_ref="trunk")),
        # Each census figure has to move when the block behind it moves, or the section is prose about a number.
        ("census-parties-moved", lambda d: _census(d).update(third_parties=_census(d)["third_parties"] - 1)),
        ("census-block-rows-moved", lambda d: _census(d).update(block_lines=_census(d)["block_lines"] + 1)),
        ("census-digest-moved", lambda d: _census(d).update(sha16="0" * 16)),
        ("census-sec3-present-moved", lambda d: _census(d)["per_condition"]["SEC-3"].update(
            present=_census(d)["per_condition"]["SEC-3"]["present"] - 3,
            none=_census(d)["per_condition"]["SEC-3"]["none"] + 3)),
    ]
    try:
        for name, edit in cells:
            inv = json.loads(base)
            try:
                edit(inv)
            except LookupError as exc:
                report("moves:" + name, False, "%s" % exc)
                continue
            rc, out = build(tree, json.dumps(inv))
            if rc:
                report("moves:" + name, True, "refused instead: %s" % out.strip().splitlines()[-1][:110])
                continue
            same = all(open(os.path.join(tree, n), encoding="utf-8").read() == read(n) for n in RECORDS)
            report("moves:" + name, not same,
                   "record text changed under the edited read" if not same
                   else "the edit produced no difference, so no published row grades it")
    finally:
        shutil.rmtree(tree, ignore_errors=True)


def live_cell():
    proc = subprocess.run([sys.executable, os.path.join(HERE, "inventory.py")],
                          capture_output=True, cwd=HERE, text=True, timeout=600)
    report("live-reread", proc.returncode == 0, (proc.stdout + proc.stderr).strip().splitlines()[-1][:150]
           if proc.returncode == 0 else "the inventory run failed: %s" % proc.stderr.strip()[:150])


def live_map_cell():
    """Fetch every route the register prints and refuse a figure the fresh read no longer gives.

    The offline cells prove the published table matches the committed read. This cell asks the network again, so a
    record that has drifted out of date — a card published after the read, a page whose placement was dropped — is
    reported here rather than left in the file. A disagreement means the record needs regenerating, not editing.
    """
    sys.path.insert(0, HERE)
    import inventory as iv
    import json
    em = json.load(open(os.path.join(HERE, "name-inventory.json"), encoding="utf-8"))["estate_map"]
    pub, wrong = map_rows_read(read("ESTATE-MAP.md")), []
    started = time.time()
    for route in sorted(pub):
        fresh = iv._surface_row(route, "live")
        if expected_cells(fresh) != pub[route]["cells"]:
            wrong.append("%s prints %s, a fresh read gives %s"
                         % (route, pub[route]["cells"], expected_cells(fresh)))
    code, _ = iv.get(iv.hub_raw(em["control"]["route"]), as_json=False)
    pos = iv._surface_row(em["positive"], "live")
    ctl_ok, pos_ok = code != 200, bool(pos["card_hits"])
    detail = ("%d routes refetched in %ds, %d disagreeing; control %s answered %s, own card counts %s"
              % (len(pub), time.time() - started, len(wrong), em["control"]["route"], code, pos["card_hits"]))
    report("map:live-routes", not wrong and ctl_ok and pos_ok, detail if not wrong and ctl_ok and pos_ok
           else "%d of %d routes disagree: %s" % (len(wrong), len(pub), "; ".join(wrong[:4])) if wrong
           else detail)


def main():
    scratch = os.environ.get("OPENSI_SCRATCH", os.path.dirname(HERE))
    missing = [d for d in SOURCE_CLONES if not os.path.isdir(os.path.join(scratch, d))]
    if missing:
        sys.exit("the pinned source clones are not reachable; set OPENSI_SCRATCH to the directory carrying %s "
                 "(absent: %s)" % (", ".join(SOURCE_CLONES), ", ".join(missing)))
    form_cells()
    drift_cell()
    anchor_cells()
    pin_cells()
    map_cells()
    census_cells()
    read_age_cells()
    mutation_cells()
    sensitivity_cells()
    if "--live" in sys.argv:
        live_cell()
    if "--live-map" in sys.argv:
        live_map_cell()
    print("check_opensi: %s" % ("PASS" if not FAILS else "FAIL " + ", ".join(FAILS)))
    return 0 if not FAILS else 1


if __name__ == "__main__":
    sys.exit(main())
