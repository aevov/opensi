# Where the designation is placed across the estate

This file is a register of placement. It states which surfaces this estate publishes carry the name
Open SI, and how many times each carries it. Every row is read: `inventory.py` fetched the bytes of
each route on 2026-12-14T09:24:29Z and counted the term in them, and `make_record.py` wrote the
tables below from those rows.

The rows at zero are kept in the register. They are surfaces of this estate that do not carry the
name, and a placement register that lists only the placements states something untrue about its own
coverage.

## How the row set and each count are obtained

- The surfaces are every Hugging Face or GitHub route named by the estate's own index page, together
  with every Space in the owner's public listing. The index page was read as 118,821 bytes of
  `https://huggingface.co/spaces/wpwakanda/aevov-site/raw/main/index.html`, which named 49 routes;
  the listing at `https://huggingface.co/api/spaces?author=wpwakanda` answered 200 and carries 17
  Spaces. A lane added to the estate index appears in this file on the next read with no edit to the
  instrument.
- The card read is that surface's `README.md` at its repository route, and the page read is a
  Space's `index.html` at the same route. Both are taken from the repository route rather than the
  served page, because a static Space adds its own markup to an HTML body and a byte count off the
  served page describes that markup rather than the file.
- The served column is the Space's own host root, `https://wpwakanda-<slug>.static.hf.space/`,
  fetched as a body. It is published beside the repository read because it is the route a reader
  arrives on, and the two counts differ by the markup the host injects.
- The count is occurrences of the pattern `open[\s\-]?si`, matched case-insensitively over the bytes
  fetched, so the three written forms of the name (`opensi`, `open si`, `open-si`) are counted by
  one rule.
- A GitHub card is read at the branch that repository reports as its default, which is the Branch
  column of the record table: main on 24 of 25 records, master on 1 of 25 records. Two shortcuts are
  refused here. `HEAD` was measured on 2026-12-14 serving the pre-push card of two estate records
  minutes after both were pushed, which would register a placement published hours earlier as
  absent, and one typed branch answers 404 wherever the default has another name.
- Two controls travel with the tables. A route assembled at random under the same namespace,
  `spaces/wpwakanda/zz8u4jknxvsx`, answered 401, which is the shape that separates a surface with
  nothing behind it from a surface that carries the name zero times. This record's own card,
  `aevov/opensi`, counted 28 occurrences; a counter reporting zero there is a broken counter rather
  than an absent placement, and the build stops on it.
- Where a route did not answer 200 the row prints that status instead of a count, so a refused read
  is neither counted as a placement nor as a gap.

## Spaces

| Surface | Card | Index page | Served page | Card bytes |
|---|---|---|---|---|
| [wpwakanda/aevcoin](https://huggingface.co/spaces/wpwakanda/aevcoin) | 8 | 2 | 2 | 15,291 |
| [wpwakanda/aevov-site](https://huggingface.co/spaces/wpwakanda/aevov-site) | 9 | 28 | 28 | 13,995 |
| [wpwakanda/auf-library](https://huggingface.co/spaces/wpwakanda/auf-library) | 7 | 13 | 13 | 17,134 |
| [wpwakanda/brax3-showcase](https://huggingface.co/spaces/wpwakanda/brax3-showcase) | 11 | 9 | 9 | 7,999 |
| [wpwakanda/isomorphic-computing](https://huggingface.co/spaces/wpwakanda/isomorphic-computing) | 8 | 14 | 14 | 14,411 |
| [wpwakanda/large-brain-model](https://huggingface.co/spaces/wpwakanda/large-brain-model) | 10 | 2 | 2 | 13,700 |
| [wpwakanda/lattice-cryptography](https://huggingface.co/spaces/wpwakanda/lattice-cryptography) | 0 | 0 | 0 | 12,429 |
| [wpwakanda/laws-of-sentience](https://huggingface.co/spaces/wpwakanda/laws-of-sentience) | 8 | 11 | 11 | 17,558 |
| [wpwakanda/opensi](https://huggingface.co/spaces/wpwakanda/opensi) | 18 | 45 | 48 | 3,329 |
| [wpwakanda/philosophy-of-intelligence](https://huggingface.co/spaces/wpwakanda/philosophy-of-intelligence) | 0 | 15 | 15 | 13,184 |
| [wpwakanda/qns](https://huggingface.co/spaces/wpwakanda/qns) | 0 | 9 | 9 | 6,186 |
| [wpwakanda/quantum-internet](https://huggingface.co/spaces/wpwakanda/quantum-internet) | 0 | 9 | 9 | 5,847 |
| [wpwakanda/quantum-typesafety](https://huggingface.co/spaces/wpwakanda/quantum-typesafety) | 8 | 7 | 7 | 11,901 |
| [wpwakanda/quantum-web](https://huggingface.co/spaces/wpwakanda/quantum-web) | 0 | 9 | 9 | 6,630 |
| [wpwakanda/thermics](https://huggingface.co/spaces/wpwakanda/thermics) | 2 | 10 | 10 | 12,676 |
| [wpwakanda/universal-brain-model-library](https://huggingface.co/spaces/wpwakanda/universal-brain-model-library) | 0 | 8 | 8 | 7,124 |
| [wpwakanda/yang-mills-priority](https://huggingface.co/spaces/wpwakanda/yang-mills-priority) | 6 | 14 | 14 | 6,408 |

## GitHub records

| Surface | Branch | Card | Card bytes |
|---|---|---|---|
| [aevcoin](https://github.com/aevov/aevcoin) | main | 12 | 10,222 |
| [Aevov-Web3](https://github.com/aevov/Aevov-Web3) | main | 0 | 25,582 |
| [Afolabi-LBM-170B-Lattice](https://github.com/aevov/Afolabi-LBM-170B-Lattice) | main | 0 | 14,421 |
| [Afolabi-LBM-170Q-Lattice](https://github.com/aevov/Afolabi-LBM-170Q-Lattice) | main | 0 | 3,669 |
| [Afolabi-LBM-170Qi-Lattice](https://github.com/aevov/Afolabi-LBM-170Qi-Lattice) | main | 0 | 3,746 |
| [Afolabi-LBM-170S-Lattice](https://github.com/aevov/Afolabi-LBM-170S-Lattice) | main | 0 | 3,795 |
| [Afolabi-LBM-170T-Lattice](https://github.com/aevov/Afolabi-LBM-170T-Lattice) | main | 0 | 6,597 |
| [APLO](https://github.com/aevov/APLO) | main | 0 | 10,186 |
| [auf-papers](https://github.com/aevov/auf-papers) | master | 11 | 33,967 |
| [cr8os-brax3-showcase](https://github.com/aevov/cr8os-brax3-showcase) | main | 0 | 1,881 |
| [cultural-structural-resonance](https://github.com/aevov/cultural-structural-resonance) | main | 9 | 10,904 |
| [neuronance-the-worlds-only-neurological-resonance-framework](https://github.com/aevov/neuronance-the-worlds-only-neurological-resonance-framework) | main | 0 | 68,622 |
| [opensi](https://github.com/aevov/opensi) | main | 28 | 11,891 |
| [philosophy-of-intelligence](https://github.com/aevov/philosophy-of-intelligence) | main | 9 | 19,387 |
| [physics-of-intelligence](https://github.com/aevov/physics-of-intelligence) | main | 9 | 37,064 |
| [QLBM](https://github.com/aevov/QLBM) | main | 0 | 16,833 |
| [qns-specification](https://github.com/aevov/qns-specification) | main | 11 | 7,757 |
| [quantum-lattice-cryptography](https://github.com/aevov/quantum-lattice-cryptography) | main | 9 | 25,512 |
| [quantum-mirror-theory](https://github.com/aevov/quantum-mirror-theory) | main | 0 | 4,332 |
| [quantum-web-standards](https://github.com/aevov/quantum-web-standards) | main | 0 | 6,980 |
| [thermics](https://github.com/aevov/thermics) | main | 9 | 12,822 |
| [universal-brain-model](https://github.com/aevov/universal-brain-model) | main | 9 | 36,612 |
| [wakanda-tech-3.0](https://github.com/aevov/wakanda-tech-3.0) | main | 0 | 5,156 |
| [wakanda-tech-4.0](https://github.com/aevov/wakanda-tech-4.0) | main | 0 | 7,107 |
| [wakanda-tech-5.0](https://github.com/aevov/wakanda-tech-5.0) | main | 0 | 6,127 |

## Dataset cards

| Surface | Card | Card bytes |
|---|---|---|
| [wpwakanda/aevov](https://huggingface.co/datasets/wpwakanda/aevov) | 0 | 39,318 |
| [wpwakanda/aevov-papers](https://huggingface.co/datasets/wpwakanda/aevov-papers) | 0 | 45,639 |
| [wpwakanda/cultural-structural-resonance](https://huggingface.co/datasets/wpwakanda/cultural-structural-resonance) | 0 | 9,689 |
| [wpwakanda/neuronance-evaluation-instruments](https://huggingface.co/datasets/wpwakanda/neuronance-evaluation-instruments) | 0 | 7,120 |
| [wpwakanda/philosophy-of-intelligence-papers](https://huggingface.co/datasets/wpwakanda/philosophy-of-intelligence-papers) | 0 | 18,234 |
| [wpwakanda/physics-of-intelligence](https://huggingface.co/datasets/wpwakanda/physics-of-intelligence) | 0 | 34,781 |
| [wpwakanda/QLBM](https://huggingface.co/datasets/wpwakanda/QLBM) | 0 | 17,090 |
| [wpwakanda/universal-brain-model](https://huggingface.co/datasets/wpwakanda/universal-brain-model) | 0 | 35,214 |

## What the register states today

21 of 50 surfaces carry the name on their card, and 16 of the 17 Spaces carry it on their index
page. By surface kind: Spaces: 17 read, 11 carrying, 6 at zero, 0 unreadable; GitHub records: 25
read, 10 carrying, 15 at zero, 0 unreadable; Datasets: 8 read, 0 carrying, 8 at zero, 0 unreadable.
Routes that answered something other than 200 at this read: 0, each printed with its status rather
than a count.

The cards that do not carry it are 29 of 50: `aevov/APLO`, `aevov/Aevov-Web3`,
`aevov/Afolabi-LBM-170B-Lattice`, `aevov/Afolabi-LBM-170Q-Lattice`,
`aevov/Afolabi-LBM-170Qi-Lattice`, `aevov/Afolabi-LBM-170S-Lattice`,
`aevov/Afolabi-LBM-170T-Lattice`, `aevov/QLBM`, `aevov/cr8os-brax3-showcase`,
`aevov/neuronance-the-worlds-only-neurological-resonance-framework`, `aevov/quantum-mirror-theory`,
`aevov/quantum-web-standards`, `aevov/wakanda-tech-3.0`, `aevov/wakanda-tech-4.0`,
`aevov/wakanda-tech-5.0`, `datasets/wpwakanda/QLBM`, `datasets/wpwakanda/aevov`,
`datasets/wpwakanda/aevov-papers`, `datasets/wpwakanda/cultural-structural-resonance`,
`datasets/wpwakanda/neuronance-evaluation-instruments`,
`datasets/wpwakanda/philosophy-of-intelligence-papers`,
`datasets/wpwakanda/physics-of-intelligence`, `datasets/wpwakanda/universal-brain-model`,
`spaces/wpwakanda/lattice-cryptography`, `spaces/wpwakanda/philosophy-of-intelligence`,
`spaces/wpwakanda/qns`, `spaces/wpwakanda/quantum-internet`, `spaces/wpwakanda/quantum-web`,
`spaces/wpwakanda/universal-brain-model-library`.

## Reading a row back

Each figure in the tables is one command:

```
curl -s https://huggingface.co/spaces/wpwakanda/<slug>/raw/main/README.md \
  | tr '\n' ' ' | grep -oiE 'open[ -]?si' | wc -l
```

The `tr` is there because the counted pattern allows a break between the two words, which is what
`open[\s\-]?si` means: a page that sets `Open` at the end of one line and `SI` at the start of the
next carries the name once. Flattening the newlines first reproduces the read; on the surfaces in
these tables the two forms of the command agree, and they can differ on a page that hyphenates the
name across a line.

For a GitHub record substitute `https://raw.githubusercontent.com/aevov/<repo>/<branch>/README.md`,
where `<branch>` is the one printed in that row's Branch column, and for the page column substitute
`raw/main/index.html`. `python3 check_opensi.py --live-map` repeats the ask for every row in this
file and refuses the record when a published figure and a fresh read disagree.

## What this register does not state

- No limit on anyone else's use of the words. A placement on this register says where this estate
  writes its own name. The designation rests on substrate conditions published with a status on each
  row in [README.md](README.md), and general, commercial and political use of the words by other
  parties is not contested here.
- No count of pages beyond the index page. Each Space in this estate publishes several pages, and
  the served column reads the one a reader arrives on. A lane's internal pages are graded by that
  lane's own checker, which is named in the records this estate cites.
- No ranking of the surfaces. A row carrying the name once and a row carrying it twenty times are
  both placements; the number is a count of occurrences in fetched bytes and measures nothing else.
