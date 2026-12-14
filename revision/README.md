# Additional recovery experiments

Run all commands from the repository root after the main installation steps. Use the default output locations. Python needs the diagnostic requirements plus scikit-learn and SciPy with isotonic_regression.

## Simulation without market data

```sh
python -m pip install -r requirements-diagnostics.txt scikit-learn "scipy>=1.12"
Rscript revision/full_interaction.R
python revision/run.py
```

The R script repeats the 100 original non-proportional hazards simulations, adding a discrete hazard with a known post-session-ten break and covariate interaction. The Python script runs the separate two-predictor comparison with fresh seeds. Section 6.4 reports both. The liquidity-recovery probability rule (LIQ-P) has lower mean Brier loss than the interaction hazard in the full design and higher loss in the reduced design. The two designs differ in several respects.

## Historical analysis and joint summary

Install the authorized snapshot with the main instructions. Run the primary historical analysis and diagnostics once before the additional checks. Use only locally generated caches.

```sh
Rscript 05_RUN_MARKET.R
python scripts/recompute_diagnostics.py
Rscript revision/full_refit.R
python revision/market.py
python revision/summarize.py
```

The full refit repeats nested estimation with shock and recovery quantiles of 0.85 and 0.50, five confirmation sessions and 30 sessions of follow-up. It retains Cox for all 1,801 eligible events. Section 5.4 reports this single alternative. The summary requires both full R runs and checks the paired scores against the reference records.

The market script computes Abdi and Ranaldo, Corwin and Schultz and Amihud correlations, asset and cohort comparisons, block intervals, reduced refits and sequential updates. It prints updated losses and counts. See Online Resource 1, Sections 10 and 11.

## Output guide

Generated files go to results/revised_design, results/interaction_check and results/revision. [Reference records](../reference/revision/) contain study outputs only.

- full_summary.json gives the full historical and simulation results. The error field records the original comparison with the baseline archive. The public summary separately checks replication means against paired.csv.
- paired.csv contains four-horizon mean Brier losses per original replication. The reported interval is pointwise for LIQ-P minus interaction.
- simulation.csv and refit.csv cover the reduced designs. The refit rows are primary then alternative.
- groups.csv reports LIQ-P minus Cox. In blocks.csv horizon zero denotes the average across horizons.
- proxy_medians.csv reports medians across assets by instrument class and period. AR and CS denote the two spread estimators. update.txt gives the mean loss over the complete test cohort and number updated.
