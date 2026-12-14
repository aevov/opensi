# Read dates and what each one bounds

Every dated figure in this repository comes from one of the reads below. A row is a statement about
the moment its read was taken, and `check_opensi.py` refuses the record when the published row and a
fresh read disagree.

| Read | Taken | Instrument | What it bounds |
|---|---|---|---|
| Holder inventory | 2026-12-14T09:56:10Z | `inventory.py` | The GitHub, Hugging Face, DNS, RDAP and served-title rows in NAME-INVENTORY.md |
| Conditions record | commit `32ae9f2f531d`, 2026-12-14 | `git show` over aevov/thermics | The 8 conditions and the status each row prints, including the 4 rows labelled not graded |
| Source papers | commit `d85bfab` | `git show` plus `pdftotext` over aevov/auf-papers | The two definition sentences and the papers' own bound quoted in README.md |
| Naming specification | commit `27c686a` | `git show` over aevov/qns-specification | The register, resolve and extension route lines cited in README.md |
| Resolver reachability | 2026-12-14T09:56:10Z | `inventory.py` | Whether the naming route is stated as live. On this read it is stated as specified and not reached |
| Laws card | 2026-12-14T09:56:10Z | HTTP read of the Space's card bytes | The 17,558 bytes and the digest quoted for the six governance sentences |
| Positioning | 2026-12-14T09:56:10Z | `inventory.py` | The two dated artefact rows and the bound sentence in POSITION.md. The deposit read took 1 ask |
| Placement register | 2026-12-14T09:58:05Z | `inventory.py`, one fetch per surface route | The counts in ESTATE-MAP.md: 50 surfaces read, 36 carrying the name on their card, 14 at zero |
| Condition census | commit `59f4c739dd2a`, 2026-12-14 | `inventory.py`, one read of the C-06 dossier bytes at that commit | The 23 third-party artefact rows and 184 cell rows behind the counts in README.md and DESIGNATION.md, including the 0 cells that state a condition |

| Route | Read on this date | Result of the read |
|---|---|---|
| aevov/opensi (held), aevov/open-si (not served) | 2026-12-14T09:56:10Z | the repository routes this designation is placed on |
| 3 Space routes, each asked twice | 2026-12-14T09:56:10Z | 1 serves the pages this record routes to and 2 answer as absent, beside the random-slug control that separates a free route from a private one |

## What moves when a read is re-taken

Re-running `inventory.py` changes `read_at`, and the generator refuses a build whose `read_at` is
not the designation date 2026-12-14, so a later reader re-reads rather than republishes stale rows.
A third party may register, rename or republish a holder at any time; the rows above state what was
returned on the date named beside them.
