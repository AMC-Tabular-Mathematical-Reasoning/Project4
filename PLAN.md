# Project plan

Work plan validated by the team on 2026-12-13, from
[`docs/Projet_4_TabMWP_plan_et_pitch.pdf`](docs/Projet_4_TabMWP_plan_et_pitch.pdf).
This file is the version we keep up to date: tick a task in the pull request that
completes it.

## Research question

When should we favour natural language reasoning, Python or SQL?

## Scope

- The benchmark and the robustness tests are the core of the work.
- Four strategies, run with the same open-source model: direct answer, Chain-of-Thought,
  Python generation and execution, SQL generation and execution.
- The model stays frozen.
- Few-shot is still to be discussed.
- Routing is a possible extension, depending on the results.
- MATA is a working resource for the team: its paper and code can guide the
  implementation. The benchmark runs the four strategies separately, without its
  scheduler or its confidence module.

## Tasks

### 0. Set up the shared project

- [x] Create our own shared repository; everyone clones this same repository.
- [ ] Download TabMWP from the PromptPG repository (only to get the data).
- [ ] Choose a common open-source model and the runtime environment; write the
      installation instructions in the README.
- [ ] Fix the four strategies: direct answer, CoT, Python generation and execution, SQL
      generation and execution.

### 1. Prepare the data and the protocol (in parallel)

- [ ] Explore TabMWP: table formats, question types, answers and solutions.
- [ ] Write the common loader that provides the question, the table and the options (if
      any), keeping the reference answers and solutions separate from the model inputs.
- [ ] Keep the official splits and select the 50 validation questions of the pilot.
- [ ] Install the dependencies, load the chosen model and check that a first call works.
- [ ] Define the scoring rules: numbers, fractions, rounding, units and text answers.
- [ ] Fix the common format of recorded results: id, strategy, answer, produced text or
      code, errors, duration and tokens.

### 2. Build the four pipelines (in parallel)

- [ ] Convert the tables into SQL tables, then implement query generation and execution.
      MATA's code can serve as a technical reference.
- [ ] Implement the CoT and Python strategies, then add the direct answer, drawing on
      relevant MATA components if needed.
- [ ] Make the strategies runnable separately and build a common launcher, to which the
      SQL pipeline is plugged.
- [ ] Write the script that compares the produced answers with the references and
      computes the metrics.
- [ ] Check that every strategy receives the same information and applies the agreed
      rules for attempts and corrections.

### 3. Check the pilot

- [ ] Run the four strategies on the same 50 questions.
- [ ] Fix table reading or conversion problems.
- [ ] Fix problems with model calls, Python execution and result recording, and those of
      the SQL pipeline.
- [ ] Check a sample of scores by hand to find errors in the evaluation script.
- [ ] Validate that the benchmark works before larger experiments.

### 4. Build the robustness tests

- [ ] Define and code the transformations: column permutations and numerical changes on
      families of verifiable problems.
- [ ] Check that the transformed tables are consistent, and recompute the expected
      answers with rules independent of the programs being evaluated.
- [ ] Link each variant to its original problem and keep the families in the same split.
- [ ] Adapt the launcher to run each strategy again on the modified tables.

### 5. Compare the methods, then finalise

- [ ] Run the experiments on validation, with the common parameters.
- [ ] Compare accuracy, robustness, cost, latency and execution failures.
- [ ] Examine a sample of errors and explain the differences between methods.
- [ ] Measure the complementarity and the possible potential of routing.
- [ ] Freeze the protocol, run the final test and write up the results.

## Resources

- [MATA repository](https://github.com/AIDASLab/MATA)
- [MATA paper](https://aclanthology.org/2026.findings-acl.1672/)
- [TabMWP data](https://github.com/lupantech/PromptPG/tree/main/data/tabmwp)
