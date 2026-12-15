# Who holds the string opensi, and what this estate holds

Every row is the shape of a read, not a judgement about entitlement. The reads were taken
2026-12-15T14:37:20Z by `inventory.py`, which is committed here so a later reader re-runs them
instead of trusting this file. Each class of read is published with the control that would falsify
it: a random sibling asked the same way at the same moment, and a top-level label that is known to
be delegated.

## GitHub logins

| Login | Held | Account | Type | Created | Public repos | What the account is |
|---|---|---|---|---|---|---|
| `opensi` | held | [/opensi](https://github.com/opensi) | Organization | 2020-03-10 | 1 | OpenSI Crafters — opensi-editor |
| `open-si` | held | [/OPEN-SI](https://github.com/OPEN-SI) | Organization | 2020-02-19 | 4 | OPEN SI — benin-citizen-portal, chatwoot, blurhash, hmdm-server |
| `OpenSI` | held | [/opensi](https://github.com/opensi) | Organization | 2020-03-10 | 1 | OpenSI Crafters — opensi-editor |
| `opensi-aevov` | not returned by the account read | - | - | - | - | read 404 at the account endpoint, which GitHub also returns for a held-but-hidden login, so this row is the read and not a guarantee |
| `opensi-project` | not returned by the account read | - | - | - | - | read 404 at the account endpoint, which GitHub also returns for a held-but-hidden login, so this row is the read and not a guarantee |
| `opensi-labs` | not returned by the account read | - | - | - | - | read 404 at the account endpoint, which GitHub also returns for a held-but-hidden login, so this row is the read and not a guarantee |
| `theopensi` | held | [/TheOpenSI](https://github.com/TheOpenSI) | Organization | 2021-12-06 | 19 | OpenSI — QML-QPF, RAG, cosmic-core, SmartGate, SYNKRASIS, OpenWebUI-CoSMIC, imu |

`github.com/opensi` is an Organization created 2020-03-10 whose repositories were last pushed
2026-09-06: opensi-editor. The estate's GitHub surface is `aevov`, a User account created 2024-02-10
whose display name carries the abbreviation ("OpenSI ≡ Aevov SI Technologies: SuperIntelligence for
ALL!"). The repository routes the estate would use were read at the same moment: aevov/opensi
(held), aevov/open-si (not served).

## Hugging Face logins

| Login | Profile route | Redirects to | Models | Datasets | Spaces | Held |
|---|---|---|---|---|---|---|
| `opensi` | 200 | OpenSI | 2 | 0 | 0 | held |
| `open-si` | 200 | open-si | 0 | 0 | 0 | held |
| `OpenSI` | 200 | OpenSI | 2 | 0 | 0 | held |

The control ask was a random profile path at the same moment and returned 404, which is what a free
login returns. `huggingface.co/OpenSI` serves 2 model repositories, named OpenSI/cognitive_AI,
OpenSI/cognitive_AI_chess. The Space routes this estate names returned spaces/wpwakanda/opensi asked
without a credential 200, with the owner's 200, spaces/WaAkanda/opensi asked without a credential
401, with the owner's 404, spaces/wpwakanda/open-si asked without a credential 401, with the owner's
404. spaces/wpwakanda/opensi answers 200 unauthenticated and 200 authenticated, and serves the pages
this record routes to. The two asks are read together because they mean different things about a
route that serves nothing: asked without a credential the Hub answers 401 for a route with no public
object and for a private Space alike, so that read alone cannot say a route is free, while asked
with the owner's credential the same route answers 404, which is what a route with no object behind
it answers. The control ask used a random slug under the same namespace:
spaces/wpwakanda/zzpzcmaxmgy answered 401 unauthenticated and 404 authenticated, so the
authenticated read distinguishes the two shapes rather than reporting a permission error for every
route. A route this designation is not published on is therefore read as absent from its
authenticated 404, not inferred from a refusal.

## Domain labels

| Label | Addresses returned | Registrar read | Registration status | Page title served |
|---|---|---|---|---|
| `opensi.com` | 165.160.13.20, 165.160.15.20 | CSC Corporate Domains, Inc. | client transfer prohibited | - |
| `opensi.io` | 165.160.13.20, 165.160.15.20 | CSC Corporate Domains, Inc. | client transfer prohibited | - |
| `opensi.ai` | 44.232.173.249, 52.40.42.113 | no registrar read | - | opensi.ai for sale \| Spaceship.com |
| `opensi.net` | 104.21.31.97, 172.67.176.47 | GoDaddy.com, LLC | client delete prohibited,client renew prohibited,client tran | Open Source Institute (OpenSI) \| University of Canberra |
| `opensi.org` | 49.212.7.57 | no registrar read | - | 秒速のグリッド。 — 青山メインランドの営業時間が提示する、時間経済学の解 - 決断のラグ（タイムロス）を引き算せよ。情報が最高値で脈動する... |
| `opensi.dev` | 15.197.225.128, 3.33.251.168 | no registrar read | - | Open Superintelligence \| Aerospace-Grade Superintelligence for Enterpr... |
| `opensi.app` | 52.20.84.62 | no registrar read | - | - |

Two random sibling labels asked the same way at the same moment returned no answer, so the answers
above are not a wildcard. 7 of 7 `opensi` labels carrying a conventional top-level resolve to an
address, which is the read that contradicts the sentence "opensi does not exist on the internet as a
domain name". What is true, and what the platform's own page states, is narrower: this estate does
not hold any of those labels, and its route for the name is QNS, which a conventional browser does
not resolve.

## Top-level labels, and the limit that places on the naming claim

| Label | Name servers returned | Delegated in the DNS root | Control read |
|---|---|---|---|
| `.quantum` | none | no | no answer for the random label |
| `.q` | none | no | no answer for the random label |
| `.com` | e.gtld-servers.net., k.gtld-servers.net., c.gtld-servers.net | yes | no answer for the random label |
| `.ai` | v0n2.nic.ai., v2n1.nic.ai., v0n3.nic.ai. | yes | no answer for the random label |

`.quantum` and `.q` carry no delegation in the root, so the absence of `opensi.quantum` from the
domain system is a property of those top-level labels and not of the string `opensi`. `com` and `ai`
are read beside them as positive controls and do return root name servers. Any published sentence of
the form "the name does not exist as a domain" must state which system it is absent from; the page
at [spaces/wpwakanda/opensi](https://huggingface.co/spaces/wpwakanda/opensi) states QNS, and this
table is the read behind it.

## The naming service this designation routes through

| Host | Addresses returned | Where the specification uses it |
|---|---|---|
| `qns.cr8os.cloud` | no answer | the register and resolve routes it documents |
| `docs.qns.cr8os.cloud` | no answer | the documentation host named at README.md:145 |
| `cr8os.cloud` | 104.21.2.184, 172.67.129.140 | the estate host the naming service is published under |
| `my.quantumcloud.one` | 104.21.16.1, 104.21.32.1 | the updated-information route named at README.md:49 |

| Ask | Route | Result of the ask |
|---|---|---|
| `opensi.q` | https://qns.cr8os.cloud/v1/resolve/opensi.q | no connection, so no answer was returned to grade |
| `myapp.q` | https://qns.cr8os.cloud/v1/resolve/myapp.q | no connection, so no answer was returned to grade |

The specification publishes the register route at `README.md:26` and the resolve route at
`README.md:34` of commit `d2d095b`, read on the date above. The resolve host returned no address on
this read, so this file states the naming route as specified in `aevov/qns-specification` and not as
reached. The example name in the specification's own line was asked beside `opensi.q` and returned
the same shape, so the empty answer is a property of the host read and not of this name.

## Re-running the reads

```
python3 inventory.py
python3 make_record.py
python3 check_opensi.py
```

`check_opensi.py` re-derives every row above from a fresh inventory and refuses the build when the
published file and the read disagree, and it grades its own refusal by editing the inventory in
memory.
