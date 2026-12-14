#!/usr/bin/env python3
"""Grade the Open SI records against the reads they publish.

The repository's claim is that every dated figure in README.md, NAME-INVENTORY.md, POSITION.md and
STATUS.md is derived rather than typed. This instrument checks that in three ways: it rebuilds the records
from the committed inventory and requires the rebuild to be byte-identical, it re-derives individual
anchors from the pinned sources and requires the published string to contain them, and it edits the
inventory in memory and requires the generator to refuse. A cell that passes without firing is reported
as unfireable, because a check that cannot fail on a wrong read is not grading the read.

    python3 check_opensi.py            # form, drift, anchor and mutation cells
    python3 check_opensi.py --live     # also re-run inventory.py and report which rows moved
"""

import hashlib
import os
import re
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
RECORDS = ["README.md", "NAME-INVENTORY.md", "POSITION.md", "STATUS.md"]
SOURCE_CLONES = ["thermics-repo", "auf-papers", "qns-specification"]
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
        wide = [i for i, l in enumerate(text.splitlines(), 1)
                if len(l) > 100 and not l.lstrip().startswith("|") and "`" not in l[:4]]
        report("width:" + name, not wide, "lines over 100 columns: %s" % wide[:6] if wide
               else "every prose line within 100 columns")
        blocks, cur = [], []
        for i, l in enumerate(text.splitlines(), 1):
            if l.lstrip().startswith("|"):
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


def mutation_cells():
    import json
    tree = temp_tree()
    base = open(os.path.join(HERE, "name-inventory.json"), encoding="utf-8").read()
    cells = [
        ("stale-read-date", lambda d: d.__setitem__("read_at", "2026-01-01T00:00:00Z")),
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
    ]
    try:
        for name, edit in cells:
            inv = json.loads(base)
            edit(inv)
            rc, out = build(tree, json.dumps(inv))
            report("refuses:" + name, rc != 0,
                   "rc %d, %s" % (rc, out.strip().splitlines()[-1][:130]) if rc != 0
                   else "the build completed, so the published row would survive a missing read")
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
    ]
    try:
        for name, edit in cells:
            inv = json.loads(base)
            edit(inv)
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


def main():
    if not all(os.path.isdir(os.path.join(os.environ.get("OPENSI_SCRATCH", os.path.dirname(HERE)), d))
               for d in SOURCE_CLONES):
        sys.exit("the pinned source clones are not reachable; set OPENSI_SCRATCH to the directory "
                 "carrying thermics-repo, auf-papers and qns-specification")
    form_cells()
    drift_cell()
    anchor_cells()
    mutation_cells()
    sensitivity_cells()
    if "--live" in sys.argv:
        live_cell()
    print("check_opensi: %s" % ("PASS" if not FAILS else "FAIL " + ", ".join(FAILS)))
    return 0 if not FAILS else 1


if __name__ == "__main__":
    sys.exit(main())
