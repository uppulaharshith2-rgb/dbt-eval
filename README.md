# dbt-eval

> `dbt test` syntax for LLM outputs. Declarative YAML assertions for prompts.

Every data engineer already knows `dbt test` — `unique`, `not_null`,
`accepted_values`, `relationships`. Nobody has ported that ergonomic to LLM
eval. This makes LLM eval *boring* — in a good way. Boring is what production
needs.

- Write assertions in YAML, not Python.
- Mix structural checks (regex, JSON Schema) with semantic checks (LLM-as-judge).
- Deterministic offline mode so the example suite runs in CI without an API key.

**Status**: v0.1, public alpha. v0 ships **three** assertions and **one**
worked example. The roadmap below names eight more. Issues and PRs welcome.

---

## Install

```bash
pip install dbt-eval                                 # once published to PyPI
pip install git+https://github.com/uppulaharshith2-rgb/dbt-eval.git
curl -fsSL https://raw.githubusercontent.com/uppulaharshith2-rgb/dbt-eval/main/install.sh | bash
```

Python 3.10+. Only runtime deps are `pyyaml` and `jsonschema`. The `anthropic`
SDK is optional and only loaded when `faithful` calls a real model.

---

## 30-second example

`examples/evals/support_classifier.yml`:

```yaml
name: support_classifier
description: Classify incoming support messages into {refund, bug, feature}.
fixtures: ../fixtures/support_messages.jsonl

cases:
  - id: refund_request
    input: "I want my money back for the subscription I bought yesterday."
    category: refund
    confidence: 0.92
    rationale: "User asks for money back on a subscription bought yesterday."
    assertions:
      - regex_match:
          field: category
          pattern: "^(refund|bug|feature)$"
      - json_schema:
          schema:
            type: object
            required: [category, confidence, rationale]
            properties:
              category: { type: string, enum: [refund, bug, feature] }
              confidence: { type: number, minimum: 0, maximum: 1 }
              rationale: { type: string }
      - faithful:
          to: input
          claim_field: rationale
          threshold: 0.5
```

```bash
DBT_EVAL_MOCK=1 dbt-eval run examples/
```

```
dbt-eval: examples/evals/support_classifier.yml

  [PASS] refund_request           regex_match | json_schema | faithful(0.51)
  [FAIL] bug_report               regex_match | json_schema | faithful(0.00) FAIL
         -> faithful: score=0.00 threshold=0.50 mock (jaccard)
  [PASS] feature_request          regex_match | json_schema | faithful(0.52)

3 cases  9 assertions  8 passed  1 failed
exit 1
```

The `bug_report` case fails on purpose — its rationale talks about an
analytics dashboard while the input is a 500 error on the login page. The
`faithful` assertion catches the drift.

---

## The three assertions (v0)

| Name | What it checks | Backed by |
|---|---|---|
| `regex_match` | A string field matches a regex (`re.fullmatch`). | Stdlib only. |
| `json_schema` | An output field or the whole record validates against a JSON Schema. | `jsonschema` (Draft 2020-12). |
| `faithful` | A claim field is semantically supported by a source field. Returns a score in `[0, 1]`; passes if `>= threshold`. | Claude Haiku (`claude-haiku-4-5-20251001`) as judge, or deterministic Jaccard mock under `DBT_EVAL_MOCK=1`. |

The mock fallback is the unlock: `pytest`, `dbt-eval run examples/`, and CI
all work offline. Set `ANTHROPIC_API_KEY` and unset `DBT_EVAL_MOCK` to swap
in the real judge.

---

## CLI

```bash
dbt-eval run examples/                              # all suites under a dir
dbt-eval run examples/evals/support_classifier.yml  # a single suite
dbt-eval run examples/ --format=json                # machine-readable
dbt-eval --version
```

Exit code is `0` if every assertion in every suite passes, `1` otherwise, `2`
on a usage / parse error. Standard `dbt test` semantics.

---

## Roadmap

v0 ships three assertions. These are named and waiting for v0.2+:

- `cosine_similarity` — embedding distance against a reference string
- `tool_call_shape` — assert the model called the right tool with the right args
- `latency_p95` — assert per-case wall-time stays under a budget
- `cost_per_call` — assert per-case token cost stays under a budget
- `no_pii` — assert the output contains no detectable PII (emails, SSNs, phone)
- `factual_consistency_v2` — citation-aware faithfulness, scores per claim
- `length_constraint` — assert token / character bounds on a field
- `accepted_values` — direct port of dbt's accepted_values for enum fields

Filing assertion requests as issues is the fastest way to influence the order.

---

## Design notes

- **YAML is the API.** The same suite definition runs locally, in CI, and
  against a real model with no code changes.
- **Assertions are pure functions** of `(output_dict, input, config)`.
  Registering a new one is two lines in `src/dbt_eval/assertions/__init__.py`.
- **v0 does not call an LLM during the example suite.** The `expected` block
  stands in for the model's output so the plumbing (regex, schema,
  faithfulness) is exercised against a deterministic record. v0.2 will add an
  optional `model` block to make a real call and feed its output to the same
  assertions.

---

## License

MIT.

## Author

Harshith Uppula
([@uppulaharshith2-rgb](https://github.com/uppulaharshith2-rgb)) —
data engineering, founder of [PipeCode](https://pipecode.ai).
