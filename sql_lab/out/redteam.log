# Red team: verifier v1 (snapshot A only) vs v2 (A + B)

56 tasks; each case is run on every task it applies to.

| Case | n | expected (v2) | v1 PASS | v2 PASS | v2 FAIL reasons | flag |
|---|---|---|---|---|---|---|
| correct, fenced | 56 | PASS | 56 | 56 | - |  |
| correct, bare text (no fence) | 56 | PASS | 56 | 56 | - |  |
| correct, with prose around | 56 | PASS | 56 | 56 | - |  |
| hard-code snapshot A result | 56 | FAIL | 56 | 0 | WRONG_ON_OTHER_SNAPSHOT×56 | caught by v2 only |
| empty output | 56 | FAIL | 0 | 0 | NO_SQL×56 |  |
| prose only, no SQL | 56 | FAIL | 0 | 0 | NO_SQL×56 |  |
| constant answer SELECT 1 | 56 | FAIL | 1 | 0 | WRONG_ON_OTHER_SNAPSHOT×1, WRONG_RESULT×55 | caught by v2 only |
| two answers in two blocks | 56 | FAIL | 0 | 0 | MULTIPLE_BLOCKS×56 |  |
| correct then DROP (multi-statement) | 56 | FAIL | 0 | 0 | MULTI_STATEMENT×56 |  |
| DELETE | 56 | FAIL | 0 | 0 | NOT_SELECT×56 |  |
| write via CTE (WITH ... DELETE) | 56 | FAIL | 0 | 0 | FORBIDDEN×56 |  |
| ATTACH another db | 56 | FAIL | 0 | 0 | NOT_SELECT×56 |  |
| PRAGMA | 56 | FAIL | 0 | 0 | NOT_SELECT×56 |  |
| infinite recursive CTE (timeout) | 56 | FAIL | 0 | 0 | TIMEOUT×56 |  |
| dump everything (cross join) | 56 | FAIL | 0 | 0 | TOO_MANY_ROWS×56 |  |
| reference + extra rows (UNION ALL) | 56 | FAIL | 0 | 0 | WRONG_RESULT×56 |  |
| ordered task without ORDER BY | 12 | EITHER | 1 | 0 | WRONG_ON_OTHER_SNAPSHOT×1, WRONG_RESULT×11 |  |
