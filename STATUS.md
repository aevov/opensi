# Read dates and what each one bounds

Every dated figure in this repository comes from one of the reads below. A row is a statement about
the moment its read was taken, and `check_opensi.py` refuses the record when the published row and a
fresh read disagree.

| Read | Taken | Instrument | What it bounds |
|---|---|---|---|
| Holder inventory | 2026-12-15T04:21:50Z | `inventory.py` | The GitHub, Hugging Face, DNS, RDAP and served-title rows in NAME-INVENTORY.md |
| Conditions record | commit `4b1de42b0f25`, 2026-12-14 | `git show` over aevov/thermics | The 8 conditions and the status each row prints, including the 4 rows labelled not graded |
| Source papers | commit `dfd9031` | `git show` plus `pdftotext` over aevov/auf-papers | The two definition sentences and the papers' own bound quoted in README.md |
| Naming specification | commit `d2d095b` | `git show` over aevov/qns-specification | The register, resolve and extension route lines cited in README.md |
| Resolver reachability | 2026-12-15T04:21:50Z | `inventory.py` | Whether the naming route is stated as live. On this read it is stated as specified and not reached |
| Laws card | 2026-12-15T04:21:50Z | HTTP read of the Space's card bytes | The 18,524 bytes and the digest quoted for the six governance sentences |
| Positioning | 2026-12-15T04:21:50Z | `inventory.py` | The two dated artefact rows and the bound sentence in POSITION.md. The deposit read took 1 ask |
| Placement register | 2026-12-15T04:23:48Z | `inventory.py`, one fetch per surface route | The counts in ESTATE-MAP.md: 51 surfaces read, 51 carrying the name on their card, 0 at zero |
| Condition census | commit `d37dce2d308c`, 2026-12-14 | `inventory.py`, one read of the C-06 dossier bytes at that commit | The 23 third-party artefact rows and 184 cell rows behind the counts in README.md and DESIGNATION.md, including the 0 cells that state a condition |

| Route | Read on this date | Result of the read |
|---|---|---|
| aevov/opensi (held), aevov/open-si (not served) | 2026-12-15T04:21:50Z | the repository routes this designation is placed on |
| 3 Space routes, each asked twice | 2026-12-15T04:21:50Z | 1 serves the pages this record routes to and 2 answer as absent, beside the random-slug control that separates a free route from a private one |

## What moves when a read is re-taken

Re-running `inventory.py` changes `read_at`. The designation day 2026-12-14 stays fixed, because the
owner directed the name on that day and every surface in the estate prints it; the read stamps do
not, because the holder table and the placement register describe the name system as it stood when
they were fetched. So `make_record.py` refuses a build on three tests of each stamp, for the
inventory read and the register read separately. A stamp whose day is earlier than 2026-12-14
describes a period before the name was directed. A stamp whose day is later than the build's own UTC
date was not written by any run of `inventory.py` on this machine. A stamp older than 1 day at the
moment of the build reports a count the estate has since moved past, and the repair is a fresh read
rather than an edit to the printed number. The three commit rows above name the commit that last
wrote the cited file, read as `git log -1 --format=%H HEAD -- <path>`, not the branch head: a later
commit touching some other file in that repository moves no pin here, because it did not move the
bytes this record digested. A third party may register, rename or republish a holder at any time;
the rows above state what was returned on the date named beside them.
