# Vision-model second opinion on the web photos

Vision model `qwen/qwen3.8-27b` on Groq (prompt language: en, photo sent at up to 1024 px), compared with the app's four-class model v2 as shipped ("not sure" below 0.30; no unknown-photo check or leaf scan). Labels come from web_images.csv. Read once; nothing was tuned on these photos. One request per photo, temperature 0.2.

| Measure | 35 photos (near-duplicates of training left out) | All 39 photos |
|---|---|---|
| Photos | 35 | 39 |
| App's model (v2) correct | 17/35 (49%) | 21/39 (54%) |
| Vision model correct ("can't tell" counts as wrong) | 31/35 (89%) | 34/39 (87%) |
| Vision model said "can't tell" or "not wheat" | 0/35 (0%) | 0/39 (0%) |
| Vision model correct when it gave an answer | 31/35 (89%) | 34/39 (87%) |
| Both agree (green) | 21/35 (60%) | 24/39 (62%) |
| ...and the shared answer is right | 17/21 (81%) | 20/24 (83%) |
| Disagree (amber warning) | 14/35 (40%) | 15/39 (38%) |
| App's model wrong: warning shown (caught) | 14/18 (78%) | 14/18 (78%) |
| App's model wrong: vision model had the right class | 14/18 (78%) | 14/18 (78%) |
| App's model wrong: both agreed on the same wrong class | 4/18 (22%) | 4/18 (22%) |
| App's model right: false warning shown | 0/17 (0%) | 1/21 (5%) |
| No comparison (either side unsure) | 0/35 (0%) | 0/39 (0%) |

Per class (35 photos):

| True class | Photos | v2 correct | Vision correct | Vision "can't tell" | Vision's most common answer |
|---|---|---|---|---|---|
| Healthy | 7 | 4 | 7 | 0 | healthy |
| Yellow rust | 9 | 4 | 7 | 0 | yellow_rust |
| Septoria | 9 | 1 | 8 | 0 | septoria |
| Other | 10 | 8 | 9 | 0 | other_wheat_condition |

Median vision response time 1.7 s (includes any rate-limit retry).
Caveat: these are public web photos, so the vision model may have seen some of them during its training; its accuracy here may be optimistic.

Per-photo results: `vision_web_eval.csv`.
