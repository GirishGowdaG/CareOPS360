# Admission forecast and policy evaluation

## Seven-day admission forecast

The target is admissions per hospital on each of the next seven India-local dates. This is a synthetic learning exercise. It has no clinical or staffing validation.

The [input generator](../integration/predictions.py) uses the published H01 encounter rows on 6 April 2026 and deterministic synthetic history for the other site-days. It supplies 365 dates per hospital, including confirmed zero days. Complete historical day counts are assumed known at day close. The fixture exercises a later revision separately. Missing 28-day windows are withheld.

[Training](../pipeline/forecast.py) uses a shared random forest with 24 trees, maximum depth 9, one worker and seed 360. Inputs include site, horizon, target weekday, current volume, one-day and seven-day lags, seven-day and 28-day rolling means, and the target weekday last week. Overlapping windows are excluded at the two time boundaries. The last 28 target dates are reserved for testing. The preceding 28 form validation. Validation chooses between the forest and seasonal baseline before final scoring.

[Run 52993879856](https://github.com/GirishGowdaG/CareOPS360/actions/runs/52993879856) selected the forest. Test mean absolute error was **1.6007 admissions** against **1.9084** for the weekly baseline. These values differ from the earlier Databricks experiment because the synthetic history differs. The test reloaded the fitted model, checked predictions and verified that a second Delta write preserved 70 distinct scores.

MLflow stores parameters, the data fingerprint, Python and library versions, residuals, model artefact and error measures by hospital and horizon. The isolated runner is disposable. Retraining is required to create another copy. Only load models from a trusted run. Re-evaluate against later actuals before considering a different use.

## Policy assistant

[Run 52995157124](https://github.com/GirishGowdaG/CareOPS360/actions/runs/52995157124) used the pinned model digests in [the model workflow](../.github/workflows/models.yml). See the upstream model and licence pages for [all-minilm](https://ollama.com/library/all-minilm:latest) and [Qwen2.5 0.5B](https://ollama.com/library/qwen2.5:0.5b). Inference stayed on the runner's loopback interface.

All ten supported wording variants returned the approved paragraph with the guide title, version and section. All five unsupported prompts were declined. Supported requests averaged 1.413 seconds and peaked at 2.218 seconds. The tests also covered H02 exclusion, withdrawal, draft and expired documents, indexing twice, a simulated outage, and a mixed question after occupancy changed. The first mixed query failed before the application separated its clauses.

The retriever uses 384-dimensional embeddings, exact cosine distance and a 0.55 distance ceiling. It is scoped to one guide and one section. The chat model is limited to quoting that paragraph or abstaining. These scores measure a small, controlled set of variants. They do not establish general retrieval accuracy or safe clinical use.
