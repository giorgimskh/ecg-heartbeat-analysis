# AI usage log

## Phase 1

The assistant drafted the repository structure, README, ignore rules, dependency
list, downloader, record lists and split, WFDB loader, annotation mapping,
ten-second plot and CSV export, offline tests, and this log.
The offline tests use simulated inputs and do not validate real MIT-BIH files.

## Phase 2

The assistant wrote the Thomas solver, natural cubic spline and derivative
evaluation, Newton and bisection methods, worked examples, tests and README
instructions. The tests include a separate dense polynomial system as a
reference. The SciPy comparison was skipped locally because SciPy was unavailable.

## Phase 3

The assistant wrote the Gaussian smoothing, slope suppression, edge linking,
peak localization, gap handling, beat matching and error calculations. It
selected the initial tuning grids, implemented A1–A4, extended the record
plot, wrote synthetic tests and prepared both README files. The assistant
checked the generated plots and ran the experiments with simulated inputs.
Real MIT-BIH performance has not been measured in this environment.

## Phase 4

The assistant generated the peak refinement functions, matching and timing
helpers, B1–B5 experiments, zoom figure, numerical verification and synthetic
tests. It chose a fixed eight-sample 360 Hz reference around a local maximum
within 50 ms of each annotation and a 90 Hz comparison to choose the spline
window. It documented these assumptions and the reference bias in both
READMEs. Tests included simulated ECG signals and an independent dense
verification of the Thomas solver. Real ECG validation remains pending.

## Phase 5

The assistant implemented detected beat windows, RR and amplitude options,
seeded k-means with restarts, N/V confusion counts, C1–C5 figures and
tables, tests and README updates. It chose balanced accuracy for sequential
tuning and kept all complete detected windows in the unsupervised fit.
The assistant ran A1–C5 on the user's cached MIT-BIH record 100 with WFDB
and verified the SciPy comparison after dependencies became available.
A two-record synthetic test checked pooling. Record 100 has one V beat,
so its sensitivity and single-record pooling results need caution.

## 300-line revision

The assistant consolidated phases 1–5 into five implementation files and
one numerical verification file. It specialized the solver to uniformly
spaced knots, simplified the plots, changed k-means to 50 fixed iterations,
and replaced the larger test suite with focused checks. It tested the
compact preview on record 100. Earlier logs describe the original version.

## Phases 6–8

The assistant implemented the seeded 90 Hz noise sweep, frozen-parameter
test evaluation, runtime log and full runner. It added a convergence stop
to k-means and corrected a division by zero exposed by the full dataset
in the parabolic peak calculation. It ran the study on all 44 cached
eligible records with runtime warnings treated as errors, checked the
split, compared the zero-noise scores with the tuning results and verified
the exported metrics. The final code has 330 implementation lines and
18 verification lines, including comments and blank lines.

The assistant updated the READMEs and drafted and compiled the seven-page
LaTeX report skeleton and eight-slide Beamer skeleton. The prompts are
for the student to replace. The student is responsible for the written
analysis, citations, personal verification and declaration. The archive
contains the generated results and excludes the ECG downloads.
