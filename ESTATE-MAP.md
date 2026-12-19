# Where the designation is placed across the estate

This file is a register of placement. It states which surfaces this estate publishes carry the name
Open SI, and how many times each carries it. Every row is read: `inventory.py` fetched the bytes of
each route on 2026-12-19T00:06:30Z and counted the term in them, and `make_record.py` wrote the
tables below from those rows.

The rows at zero are kept in the register. They are surfaces of this estate that do not carry the
name, and a placement register that lists only the placements states something untrue about its own
coverage.

## How the row set and each count are obtained

- The surfaces are every Hugging Face or GitHub route named by the estate's own index page, together
  with every Space in the owner's public listing. The index page was read as 148,188 bytes of
  `https://huggingface.co/spaces/wpwakanda/aevov-site/raw/main/index.html`, which named 60 routes;
  the listing at `https://huggingface.co/api/spaces?author=wpwakanda` answered 200 and carries 23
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
  column of the record table: main on 29 of 30 records, master on 1 of 30 records. Two shortcuts are
  refused here. `HEAD` was measured on 2026-12-14 serving the pre-push card of two estate records
  minutes after both were pushed, which would register a placement published hours earlier as
  absent, and one typed branch answers 404 wherever the default has another name.
- Two controls travel with the tables. A route assembled at random under the same namespace,
  `spaces/wpwakanda/zzizw4li5jgx`, answered 401, which is the shape that separates a surface with
  nothing behind it from a surface that carries the name zero times. This record's own card,
  `aevov/opensi`, counted 30 occurrences; a counter reporting zero there is a broken counter rather
  than an absent placement, and the build stops on it.
- Where a route did not answer 200 the row prints that status instead of a count, so a refused read
  is neither counted as a placement nor as a gap.

## Spaces

| Surface | Card | Index page | Served page | Card bytes |
|---|---|---|---|---|
| [wpwakanda/aevcoin](https://huggingface.co/spaces/wpwakanda/aevcoin) | 10 | 2 | 2 | 19,119 |
| [wpwakanda/aevov-site](https://huggingface.co/spaces/wpwakanda/aevov-site) | 12 | 34 | 34 | 22,477 |
| [wpwakanda/auf-library](https://huggingface.co/spaces/wpwakanda/auf-library) | 13 | 28 | 28 | 28,006 |
| [wpwakanda/base20-agi-asi](https://huggingface.co/spaces/wpwakanda/base20-agi-asi) | 7 | 5 | 5 | 35,681 |
| [wpwakanda/brain-to-brain-interface](https://huggingface.co/spaces/wpwakanda/brain-to-brain-interface) | 2 | 14 | 14 | 5,858 |
| [wpwakanda/brax3-showcase](https://huggingface.co/spaces/wpwakanda/brax3-showcase) | 13 | 9 | 9 | 12,099 |
| [wpwakanda/geometric-reasoning](https://huggingface.co/spaces/wpwakanda/geometric-reasoning) | 4 | 15 | 15 | 6,713 |
| [wpwakanda/isomorphic-computing](https://huggingface.co/spaces/wpwakanda/isomorphic-computing) | 10 | 14 | 14 | 18,927 |
| [wpwakanda/large-brain-model](https://huggingface.co/spaces/wpwakanda/large-brain-model) | 12 | 3 | 3 | 24,603 |
| [wpwakanda/lattice-cryptography](https://huggingface.co/spaces/wpwakanda/lattice-cryptography) | 11 | 16 | 16 | 26,445 |
| [wpwakanda/laws-of-sentience](https://huggingface.co/spaces/wpwakanda/laws-of-sentience) | 11 | 12 | 12 | 35,034 |
| [wpwakanda/openmeshwork](https://huggingface.co/spaces/wpwakanda/openmeshwork) | 6 | 27 | 27 | 7,912 |
| [wpwakanda/opensi](https://huggingface.co/spaces/wpwakanda/opensi) | 26 | 43 | 46 | 11,847 |
| [wpwakanda/philosophy-of-intelligence](https://huggingface.co/spaces/wpwakanda/philosophy-of-intelligence) | 11 | 24 | 24 | 19,388 |
| [wpwakanda/qns](https://huggingface.co/spaces/wpwakanda/qns) | 10 | 9 | 9 | 12,061 |
| [wpwakanda/quantum-internet](https://huggingface.co/spaces/wpwakanda/quantum-internet) | 10 | 9 | 9 | 9,545 |
| [wpwakanda/quantum-typesafety](https://huggingface.co/spaces/wpwakanda/quantum-typesafety) | 10 | 7 | 7 | 15,881 |
| [wpwakanda/quantum-web](https://huggingface.co/spaces/wpwakanda/quantum-web) | 11 | 10 | 10 | 18,648 |
| [wpwakanda/sapienta-haven](https://huggingface.co/spaces/wpwakanda/sapienta-haven) | 2 | 5 | 5 | 7,868 |
| [wpwakanda/speed-to-quantum](https://huggingface.co/spaces/wpwakanda/speed-to-quantum) | 3 | 12 | 12 | 6,558 |
| [wpwakanda/thermics](https://huggingface.co/spaces/wpwakanda/thermics) | 2 | 20 | 20 | 19,952 |
| [wpwakanda/universal-brain-model-library](https://huggingface.co/spaces/wpwakanda/universal-brain-model-library) | 11 | 8 | 8 | 13,459 |
| [wpwakanda/yang-mills-priority](https://huggingface.co/spaces/wpwakanda/yang-mills-priority) | 9 | 20 | 20 | 17,704 |

## GitHub records

| Surface | Branch | Card | Card bytes |
|---|---|---|---|
| [aevcoin](https://github.com/aevov/aevcoin) | main | 12 | 10,222 |
| [Aevov-Web3](https://github.com/aevov/Aevov-Web3) | main | 16 | 31,169 |
| [Afolabi-LBM-170B-Lattice](https://github.com/aevov/Afolabi-LBM-170B-Lattice) | main | 15 | 18,192 |
| [Afolabi-LBM-170Q-Lattice](https://github.com/aevov/Afolabi-LBM-170Q-Lattice) | main | 16 | 9,178 |
| [Afolabi-LBM-170Qi-Lattice](https://github.com/aevov/Afolabi-LBM-170Qi-Lattice) | main | 16 | 9,255 |
| [Afolabi-LBM-170S-Lattice](https://github.com/aevov/Afolabi-LBM-170S-Lattice) | main | 16 | 9,303 |
| [Afolabi-LBM-170T-Lattice](https://github.com/aevov/Afolabi-LBM-170T-Lattice) | main | 16 | 12,103 |
| [APLO](https://github.com/aevov/APLO) | main | 16 | 15,777 |
| [auf-papers](https://github.com/aevov/auf-papers) | master | 17 | 38,026 |
| [brain-to-brain-interface](https://github.com/aevov/brain-to-brain-interface) | main | 0 | 30,970 |
| [cr8os-brax3-showcase](https://github.com/aevov/cr8os-brax3-showcase) | main | 16 | 5,636 |
| [cultural-structural-resonance](https://github.com/aevov/cultural-structural-resonance) | main | 9 | 10,904 |
| [neuronance-the-worlds-only-neurological-resonance-framework](https://github.com/aevov/neuronance-the-worlds-only-neurological-resonance-framework) | main | 16 | 74,242 |
| [openmeshwork](https://github.com/aevov/openmeshwork) | main | 7 | 11,529 |
| [opensi](https://github.com/aevov/opensi) | main | 30 | 14,983 |
| [philosophy-of-intelligence](https://github.com/aevov/philosophy-of-intelligence) | main | 9 | 19,387 |
| [physics-of-intelligence](https://github.com/aevov/physics-of-intelligence) | main | 9 | 37,495 |
| [QLBM](https://github.com/aevov/QLBM) | main | 24 | 22,114 |
| [qns-specification](https://github.com/aevov/qns-specification) | main | 11 | 7,757 |
| [quantum-lattice-cryptography](https://github.com/aevov/quantum-lattice-cryptography) | main | 9 | 25,512 |
| [quantum-mirror-theory](https://github.com/aevov/quantum-mirror-theory) | main | 16 | 9,923 |
| [quantum-web-standards](https://github.com/aevov/quantum-web-standards) | main | 16 | 12,661 |
| [sapienta-haven](https://github.com/aevov/sapienta-haven) | main | 1 | 15,076 |
| [speed-to-quantum](https://github.com/aevov/speed-to-quantum) | main | 2 | 31,296 |
| [thermics](https://github.com/aevov/thermics) | main | 9 | 12,822 |
| [universal-brain-model](https://github.com/aevov/universal-brain-model) | main | 9 | 36,612 |
| [wakanda-tech-3.0](https://github.com/aevov/wakanda-tech-3.0) | main | 16 | 10,616 |
| [wakanda-tech-4.0](https://github.com/aevov/wakanda-tech-4.0) | main | 16 | 12,700 |
| [wakanda-tech-5.0](https://github.com/aevov/wakanda-tech-5.0) | main | 18 | 12,690 |
| [Worlds-Only-Lattice-and-Geometric-Reasoning-Protocol](https://github.com/aevov/Worlds-Only-Lattice-and-Geometric-Reasoning-Protocol) | main | 0 | 16,913 |

## Dataset cards

| Surface | Card | Card bytes |
|---|---|---|
| [wpwakanda/aevov](https://huggingface.co/datasets/wpwakanda/aevov) | 18 | 44,974 |
| [wpwakanda/aevov-papers](https://huggingface.co/datasets/wpwakanda/aevov-papers) | 18 | 51,300 |
| [wpwakanda/cultural-structural-resonance](https://huggingface.co/datasets/wpwakanda/cultural-structural-resonance) | 11 | 11,500 |
| [wpwakanda/neuronance-evaluation-instruments](https://huggingface.co/datasets/wpwakanda/neuronance-evaluation-instruments) | 18 | 12,800 |
| [wpwakanda/philosophy-of-intelligence-papers](https://huggingface.co/datasets/wpwakanda/philosophy-of-intelligence-papers) | 11 | 20,232 |
| [wpwakanda/physics-of-intelligence](https://huggingface.co/datasets/wpwakanda/physics-of-intelligence) | 11 | 37,881 |
| [wpwakanda/QLBM](https://huggingface.co/datasets/wpwakanda/QLBM) | 26 | 22,415 |
| [wpwakanda/universal-brain-model](https://huggingface.co/datasets/wpwakanda/universal-brain-model) | 11 | 36,898 |

## What the register states today

59 of 61 surfaces carry the name on their card, and 23 of the 23 Spaces carry it on their index
page. By surface kind: Spaces: 23 read, 23 carrying, 0 at zero, 0 unreadable; GitHub records: 30
read, 28 carrying, 2 at zero, 0 unreadable; Datasets: 8 read, 8 carrying, 0 at zero, 0 unreadable.
Routes that answered something other than 200 at this read: 0, each printed with its status rather
than a count.

The cards that do not carry it are 2 of 61:
`aevov/Worlds-Only-Lattice-and-Geometric-Reasoning-Protocol`, `aevov/brain-to-brain-interface`.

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
