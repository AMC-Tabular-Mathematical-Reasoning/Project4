# Experiments

One file per experiment, named `YYYY-MM-DD-short-name.md` (for example
`2026-12-20-cot-vs-python-pilot.md`). Log everything, including failed or inconclusive runs:
a negative result is still a result, and it saves a teammate from running it again.

One file per experiment, rather than one big log, avoids merge conflicts when several
people log runs on parallel branches.

Solid results that are useful for the final presentation are promoted to
[`../FINDINGS.md`](../FINDINGS.md) after team review.

## Models

Every model used in an experiment, listed once. Experiment files refer to a model by its
name in this table.

| Name | Hugging Face id | Size | Quantization | Weights location | Notes |
|------|-----------------|------|--------------|------------------|-------|
| _example-qwen7b_ | _Qwen/Qwen2.5-7B-Instruct_ | _7B_ | _4-bit_ | _HF Hub, downloaded at runtime_ | _replace this example row_ |

Weights never go into git. Fine-tuned weights go to the Hugging Face Hub, and the
"Weights location" column links to them.

## Template

Copy this into a new file:

```markdown
# <Short title>

- Date: YYYY-MM-DD
- Author:
- Branch / PR:
- Model: <name from the Models table>
- Strategy: direct | CoT | Python | SQL | other
- Data: split, number of questions, robustness transformation (if any)
- Settings: number of shots, temperature, seed, prompt version
- Reproduce: command or notebook

## Results

| Metric | Value |
|--------|-------|
| Accuracy | |

## Observations

What worked, what did not, surprises, examples of errors.

## Next step
```
