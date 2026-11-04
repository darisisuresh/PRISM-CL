# Protocol, uncertainty, and interpretation

The expanded matrix has 66 configurations × 20 seeds = 1,320 runs:
12 core, 9 ablations, 3 matched no-attack controls, 12 additional-attack, 6 quorum,
9 additional heterogeneity, 3 larger-dimension, 3 correlated-outage and 9 budget
configurations. The new dynamic-quantization control contributes 20 runs. All numerical
fields from the preceding 1,300 runs match, excluding machine-dependent process timings.

## Round horizons and costs

Fixed-horizon suites stop after 25 attempts. Budget suites instead allow up to 300
attempts and stop at the assigned criterion: 10 commits, a 13,248-byte upper bound, or
a 4.75-second modeled-time upper bound. They can exceed 25 attempts/commits. A baseline
mean of 26.15 commits in the time-controlled suite is therefore consistent.

The time model assumes parallel sites, 10 ms compute, and capped synthetic upload delay.
Cryptographic time and real network latency are not measured. Serialization counts
value payload only; the fixed 64-byte metadata allowance enters byte totals, not delay.
The dynamic quantizer adds an 8-byte scale to serialization and bytes. Attempted
bytes are charged even when the modeled deadline fails. Whole-round budgets leave slack.

## Quantization and acceptance

Fixed quantization saturates at ±0.20 even in fixed-quantizer no-clipping controls.
DynamicQuant-only uses no L2 clipping or fixed-range saturation: scale=max(abs(delta)),
signed 16-bit coordinate rounding, and one float64 scale. The zero vector remains zero.
It isolates compression from range restriction under the declared byte model.

Screening requires at least four arrivals. The q=3–8 sweep changes the post-screen
survivor threshold while keeping that arrival requirement fixed. This is an experimental
convention, not a Byzantine theorem. No rejected vector is restored.

## Metrics and intervals

Source-site compromise provides synthetic ground truth; a positive prediction is rejection.
TP/FP count rejected compromised/honest-origin vectors, while FN/TN count retained
compromised/honest-origin vectors before quorum acceptance. Quorum abort is not detection.
Precision=TP/(TP+FP), recall=TP/(TP+FN), FPR=FP/(FP+TN), FNR=FN/(TP+FN).
Undefined precision remains NaN in raw CSV and null in summaries.

Accepted-update counts include only site vectors actually used in committed global rounds.
updates_per_commit is a within-run ratio; summary means average these seed-level ratios.
Equal global commits do not equate accepted site-update counts or resource costs.

Uncertainty uses independent matched seeds. Rates use 10,000 percentile bootstrap
resamples with a fixed seed. Other reported scalar means and paired AUROC/ASR changes
use two-sided 95% Student-t intervals. These exploratory comparisons are unadjusted for
multiplicity; no hospital/patient-population confidence claim follows.

Backdoor changes subtract the matched no-attack triggered control within seed before
averaging; they are not differences of rounded displayed means. PRISM-v2's change
is about 0.33 percentage points with an interval spanning zero, not a general defense proof.

## Site and population evidence

Each generated site supplies 320 training and 80 test records. A separate centered
2,400-record holdout is shared across policies. The pooled hospital mixture concatenates
the eight 80-record test subsets. These test populations differ in case mix and size.
site_metrics_v4.csv retains the eight-site dependence inside each seed. Figure S1
shows per-site distributions, rather than treating all site/seed values as independent.

## Remaining limits

Adaptive screening evasion, strong heterogeneity, and costly quorum aborts remain
observed weaknesses. No approved clinical data, formal DP accountant, audited secure
aggregation, measured hospital WAN traffic, or integrated private/distributed recovery
is supplied. SQLite tests concern a separate local transaction boundary only.
