# Project plan

Work plan validated by the team on 2026-12-13. The original document (plan and pitch) is
[`docs/Projet_4_TabMWP_plan_et_pitch.pdf`](docs/Projet_4_TabMWP_plan_et_pitch.pdf);
this file is the version we keep up to date.

## Research question

When should a language model answer a tabular math problem in natural language, with a
Python program, or with a SQL query?

## Scope

- **Core**: a reproducible benchmark of four strategies on TabMWP with the same frozen
  open-source model, plus robustness tests on controlled changes to the tables.
  1. Direct answer.
  2. Chain-of-Thought: reasoning written in natural language.
  3. Python: the model writes a program, we execute it to get the answer.
  4. SQL: the model writes a query on the table, we execute it to get the answer.
- **Fixed**: the model is not trained or fine-tuned.
- **To discuss**: few-shot examples (see Open decisions).
- **Optional extension**: a router that picks a strategy per question, only if the
  results show enough complementarity between strategies.
- **MATA** ([paper](https://aclanthology.org/2026.findings-acl.1672/),
  [code](https://github.com/AIDASLab/MATA)) is a working reference for the implementation.
  Our benchmark runs the four strategies separately, without MATA's scheduler or
  confidence checker.

## Tasks

Tick a task in the pull request that completes it.

### 0. Set up the shared project

- [x] Create the shared repository (pull request #1).
- [ ] Each team member clones the repository and opens Claude Code at its root.
- [ ] Download TabMWP from the PromptPG repository into `data/` (gitignored).
- [ ] Choose a common open-source model and the runtime environment; write the
      installation steps in `README.md`.
- [ ] Fix the four strategies: direct answer, CoT, Python generation and execution,
      SQL generation and execution.

### 1. Prepare the data and the protocol

- [ ] Explore TabMWP: table formats, question types, answers and solutions.
- [ ] Write the common loader: it gives the question, the table and the options (if
      any), and keeps the reference answers and solutions apart from the model inputs.
- [ ] Keep the official splits; select the 50 validation questions of the pilot.
- [ ] Install the dependencies, load the chosen model and check that a first call works.
- [ ] Define the scoring rules: numbers, fractions, rounding, units and text answers.
      Start from PromptPG's `normalize_answer` (`run_gpt3/run_gpt3.py`) and
      `extract_prediction` (`run_gpt3/utilities.py`), so that our scores stay comparable
      to published ones.
- [ ] Fix the common format of saved results: question id, strategy, answer, generated
      text or code, errors, duration and tokens.

### 2. Build the four pipelines

- [ ] Convert the tables into SQL tables, then implement SQL query generation and
      execution (MATA's code can serve as a technical reference).
- [ ] Implement the CoT and Python strategies, then the direct answer (reuse relevant
      MATA components if useful).
- [ ] Make each strategy runnable on its own, and build a common launcher that runs any
      of the four.
- [ ] Write the script that compares the produced answers with the references and
      computes the metrics.
- [ ] Check that every strategy receives the same information and applies the agreed
      rules for retries and corrections.

### 3. Check the pilot

- [ ] Run the four strategies on the same 50 questions.
- [ ] Fix table reading and conversion problems.
- [ ] Fix model call, Python execution, SQL pipeline and result logging problems.
- [ ] Check a sample of scores by hand to catch errors in the scoring script.
- [ ] Validate that the benchmark works before larger experiments.

### 4. Build the robustness tests

- [ ] Define and code the transformations: column permutations, and numerical changes
      on families of problems whose answer can be verified.
- [ ] Check that transformed tables are consistent, and recompute the expected answers
      with rules that do not depend on the programs being evaluated.
- [ ] Link each variant to its original problem, and keep a problem and its variants in
      the same split.
- [ ] Adapt the launcher to run each strategy again on the modified tables.

### 5. Compare the methods and finalise

- [ ] Run the experiments on validation with the common parameters.
- [ ] Compare accuracy, robustness, cost, latency and execution failures.
- [ ] Examine a sample of errors and explain the differences between methods.
- [ ] Measure the complementarity of the strategies and the potential of a router.
- [ ] Freeze the protocol, run the final test and write up the results.

## Open decisions

Each decision is written here with its date once the team has settled it.

- **Model and runtime environment.** The lecturer asked which model we chose (pitch,
  2026-12-15).
- **Few-shot or zero-shot.** If few-shot: examples taken from the train split only, and
  the same number of examples for every strategy.
- **Retries.** How many attempts a Python or SQL program gets when its execution fails,
  and whether the error message is sent back to the model. The same rule for both.
- **Run sizes.** Validation: the full dev split (7,686 questions) or PromptPG's
  1,000-question `dev1k` subset. Final test: the full test split (7,686 questions) or
  `test1k`.
- **Robustness.** Which problem families can be verified after a numerical change, and
  how robustness is measured (for example, the share of correct answers that stay
  correct on the variants).
- **Deliverables.** Report format and deadline, length of the final presentation.

## How we work

- One task (or a few closely related ones) per branch `<type>/<short-description>` and
  per pull request, following [`CLAUDE.md`](CLAUDE.md).
- Every run gets a file in [`experiments/`](experiments/); solid results go to
  [`FINDINGS.md`](FINDINGS.md).
- The test split is used only for the final evaluation.

## Resources

- TabMWP data: [`data/tabmwp` in the PromptPG repository](https://github.com/lupantech/PromptPG/tree/main/data/tabmwp)
- PromptPG: [repository](https://github.com/lupantech/PromptPG), [paper](https://arxiv.org/abs/2209.14610)
- MATA: [paper](https://aclanthology.org/2026.findings-acl.1672/), [repository](https://github.com/AIDASLab/MATA)
