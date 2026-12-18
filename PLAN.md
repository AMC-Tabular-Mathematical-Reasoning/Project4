# Project plan

Work plan validated by the team on 2026-12-13, from
[`docs/Projet_4_TabMWP_plan_et_pitch.pdf`](docs/Projet_4_TabMWP_plan_et_pitch.pdf),
completed after review on 2026-12-15 (see [Changes since the validated plan](#changes-since-the-validated-plan)).
This file is the version we keep up to date: tick a task in the pull request that
completes it.

## Research question

When should we favour natural language reasoning, Python or SQL?

## Scope

- The benchmark and the robustness tests are the core of the work.
- Three strategies, run with the same open-source model: Chain-of-Thought (CoT), Python
  code generation and execution, SQL query generation and execution.
- The model stays frozen.
- All strategies start zero-shot. Few-shot, routing and an LLM judge are possible
  extensions (step 7), if time allows; routing also depends on the results.
- MATA is a working resource for the team: its paper and code can guide the
  implementation. The benchmark runs the three strategies separately, without its
  scheduler or its confidence module.

## Tasks

### 0. Set up the shared project

- [x] Create our own shared repository; everyone clones this same repository.
- [x] Download TabMWP from the PromptPG repository (only to get the data).
- [x] Choose a common open-source model and the runtime environment; write the
      installation instructions in the README.
- [x] Fix the three strategies: CoT, Python generation and execution, SQL generation and
      execution.

### 1. Prepare the data and the protocol (in parallel)

- [ ] Explore TabMWP: table formats, question types, answers and solutions.
- [ ] Write the common loader that provides the question, the table and the options (if
      any), keeping the reference answers and solutions separate from the model inputs.
- [ ] Keep the official splits and select the 50 validation questions of the pilot.
- [ ] Fix the sizes of the validation and final test sets (full splits of 7,686
      questions each, or subsets) according to the compute budget.
- [ ] Install the dependencies, load the chosen model and check that a first call works.
- [ ] Define the scoring rules: numbers, fractions, rounding, units and text answers.
      Stay as close as possible to PromptPG's evaluation, so that our scores remain
      comparable to published results.
- [ ] Define the rule for attempts and corrections: how many attempts a Python or SQL
      program gets when it fails, and whether the error message is sent back to the
      model. The same rule for both, and the extra calls are counted in the cost.
- [ ] Fix the common format of recorded results: id, strategy, answer, produced text or
      code, errors, duration and tokens.

### 2. Build the three pipelines (in parallel)

- [ ] Convert the tables into SQL tables, then implement query generation and execution.
      MATA's code can serve as a technical reference.
- [ ] Implement the CoT and Python strategies, drawing on relevant MATA components if
      needed.
- [ ] Make the strategies runnable separately and build a common launcher, to which the
      SQL pipeline is plugged.
- [ ] Build the prompts so that examples can be added later (few-shot, step 7) without
      changing the pipelines.
- [ ] Write the script that compares the produced answers with the references and
      computes the metrics.
- [ ] Check that every strategy receives the same information and applies the agreed
      rules for attempts and corrections.

### 3. Check the pilot

- [ ] Run the three strategies on the same 50 questions.
- [ ] Fix table reading or conversion problems.
- [ ] Fix problems with model calls, Python execution and result recording, and those of
      the SQL pipeline.
- [ ] Check a sample of scores by hand to find errors in the evaluation script.
- [ ] Validate that the benchmark works before larger experiments.

### 4. Build the robustness tests

- [ ] Define and code the transformations: column permutations and numerical changes on
      families of verifiable problems. Leave out tables whose column order carries
      meaning, such as stem-and-leaf plots.
- [ ] Check that the transformed tables are consistent, and recompute the expected
      answers with rules independent of the programs being evaluated.
- [ ] Before using a recomputation rule on variants, check that it gives back the
      reference answer on the original tables.
- [ ] Link each variant to its original problem and keep the families in the same split.
- [ ] Define the robustness measure, for example the share of answers correct on the
      original problem that stay correct on its variants.
- [ ] Adapt the launcher to run each strategy again on the modified tables.

### 5. Compare the methods, then finalise

- [ ] Run the experiments on validation, with the common parameters.
- [ ] Compare accuracy, inference time and token consumption, and the robustness measured
      on the transformations of step 4, with confidence intervals and paired comparisons
      (all strategies answer the same questions).
- [ ] Examine a sample of errors and explain the differences between methods, sorting
      them by origin: table reading, choice of operations, calculation, execution or
      answer format.
- [ ] Measure the complementarity and the possible potential of routing.
- [ ] Freeze the protocol, run the final test and write up the results.

### 6. Report and presentation

- [ ] Check the expected report format and deadline, and the length of the final
      presentation.
- [ ] Write the report.
- [ ] Prepare the slides and rehearse the final presentation.

### 7. Possible extensions, if time allows

- [ ] Few-shot: rerun the strategies with examples from the train split only, the same
      number for every strategy. Published TabMWP results are often few-shot, so this
      also brings our scores closer to them.
- [ ] Routing: build a router that picks a strategy per question, only if step 5 shows
      enough complementarity.
- [ ] LLM as a judge (bonus): use an LLM to evaluate the reasoning steps or the generated
      code.

## Resources

- [MATA repository](https://github.com/AIDASLab/MATA)
- [MATA paper](https://aclanthology.org/2026.findings-acl.1672/)
- [TabMWP data](https://github.com/lupantech/PromptPG/tree/main/data/tabmwp)

## Changes since the validated plan

Added on 2026-12-15 after a review of the plan; everything else is the plan validated on
2026-12-13.

- Few-shot (left "to discuss" in the validated plan): all strategies start zero-shot, and
  few-shot becomes an extension if time allows (decided on 2026-12-15). Step 2 builds the
  prompts so that examples can be added later.
- Step 1: fix the sizes of the validation and test sets; define the rule for attempts and
  corrections (the plan referred to "agreed rules" without a task to agree on them); keep
  the scoring close to PromptPG's for comparability.
- Step 4: leave out tables where column order carries meaning (stem-and-leaf plots are
  about 14 % of the 1,000-question test subset); check each recomputation rule on the
  original tables; define the robustness measure.
- Step 5: confidence intervals and paired comparisons; error categories taken from the
  pitch (reading, operations, calculation) plus execution and format errors.
- Step 6 (new): report and presentation, which carry the grade but were not in the plan.
- Step 7 (new): the possible extensions, few-shot and routing, gathered as optional tasks.
- Strategies: the direct answer is dropped, the benchmark compares three strategies (CoT,
  Python, SQL), as in the project abstract (decided on 2026-12-15).
- Step 5: metrics aligned with the project abstract (accuracy, inference time, token
  consumption, plus robustness).
- Step 7: LLM as a judge added as a bonus idea.
