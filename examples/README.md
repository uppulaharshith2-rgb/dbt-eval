# examples/

Three cases against one classifier prompt — refund, bug, feature.

Run:

```bash
dbt-eval run examples/
```

Two cases pass, one fails on purpose: `bug_report` has a rationale that talks
about an analytics dashboard while the input is a login 500 error. The
`faithful` assertion catches it.

The `regex_match` and `json_schema` assertions catch shape errors
(unknown category, missing field, confidence out of range). The `faithful`
assertion catches semantic drift — when the model fabricates a rationale that
isn't actually supported by the input.

Under `DBT_EVAL_MOCK=1` (or with no `ANTHROPIC_API_KEY`), `faithful` falls
back to a deterministic Jaccard-similarity scorer so the demo runs offline.
With a real key, swap the env var off and you get Claude Haiku as judge.
