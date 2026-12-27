# Notebook Contract `S1.2b`: Research-Grade Colab Notebook

Target: `notebooks/id_macrofinancial_regimes.ipynb`. A reader who runs nothing must be able to follow the question, each choice, the evidence, and the limits. Standard: a replication notebook a Scopus-indexed journal referee can audit. This is a quality target, not a publication promise.

## 1. Rule for every subchapter

A code cell without the surrounding reasoning fails review. Each analytical subchapter has, in this order:

1. **Question** - one sentence.
2. **Decision point** - table: options considered, choice, reason, cost of the choice, what evidence would reverse it. State whether it was locked before or after seeing results.
3. **Method** - equation in LaTeX, symbols defined, assumptions named.
4. **Evidence** - short code cell that loads or calls `scripts/`; no econometrics re-implemented in cells.
5. **Reading** - what the table or figure shows, with numbers read from artifacts at run time, never typed by hand.
6. **Limit** - what this result does not show.

## 2. Chapters

| Ch. | Title | Subchapters |
|---|---|---|
| 0 | Abstract, reader guide, and environment | 0.1 Structured abstract; 0.2 Reading paths (examiner, referee, practitioner); 0.3 Environment, package versions, and bootstrap |
| 1 | Research problem and contribution | 1.1 Problem; 1.2 Research questions `RQ1-RQ4`; 1.3 Contribution and what is NOT new; 1.4 Claim boundaries and rejected approaches (`K03`, `K06`, `K08`, `K11`, `K14`) with the reason each failed |
| 2 | Related work and gap | 2.1 Specification-curve and multiverse analysis; 2.2 External factors in emerging markets; 2.3 Real-time data and filter critiques; 2.4 Gap statement (`B02`: N1 narrowed, N2 open, `A13` full-text check still pending) |
| 3 | Data | 3.1 Sources, licences to verify, and lineage; 3.2 Data dictionary with units and transforms; 3.3 Coverage and missing values; 3.4 Descriptive statistics by period; 3.5 Persistence and correlation; 3.6 Sealed 2026 holdout |
| 4 | Measurement design | 4.1 Composite construction; 4.2 Decision: credit sign; 4.3 Decision: interest-rate measure; 4.4 Decision: equal weights and full-sample z-scores; 4.5 One-sided HP gap and its critique; 4.6 The 9-version grid |
| 5 | Results I: what survives measurement choices | 5.1 Specification curve; 5.2 Recovery times (`B14`); 5.3 Credit sign (`B05`); 5.4 Interest rate (`B07`); 5.5 Invariant versus fragile claims |
| 6 | Results II: global co-movement (`B11`) | 6.1 Factors and Amendment `A1`; 6.2 Full versus ex-1997-99; 6.3 Shapley shares; 6.4 Chance benchmark; 6.5 Rolling 40Q; 6.6 Sensitivity specs |
| 7 | Results III: data revisions (`B08`) | 7.1 Vintage design; 7.2 Revision ledger; 7.3 Do conclusions survive |
| 8 | Discussion | 8.1 Answers to `RQ1-RQ4`; 8.2 Threats to validity (construct, internal, statistical, external); 8.3 Implications a policy reader may and may not draw; 8.4 Next studies (`B06`, `A29`, `B01`, `B03`, `B09`) |
| 9 | Reproducibility | 9.1 SHA-256 and Colab receipts; 9.2 No-look-ahead tests; 9.3 Decision log (all decisions in one table, with lock date); 9.4 Deviations from pre-registration (`A1`, including the nominal-series error); 9.5 Checklist; 9.6 References |

`RQ1` which conclusions survive all 9 versions; `RQ2` which depend on credit sign or rate measure; `RQ3` how much variance co-moves with global factors, above chance and outside 1997-99; `RQ4` whether data revisions change `RQ1`.

## 3. Figures and tables (minimum)

- `F1` five indicators as small multiples with crisis windows shaded.
- `F2` specification curve: 9 versions ranked, with a choice matrix below.
- `F3` nine index versions over time, reference version emphasized.
- `F4` recovery-time dot plot, censored cases drawn differently.
- `F5` credit-to-GDP and one-sided trend with gap.
- `F6` `R^2` full versus ex-1997-99 with the chance-benchmark band.
- `F7` stacked Shapley shares.
- `F8` rolling 40Q `R^2`.
- `F9` revision size by indicator with the 5% line.
- `T1` data dictionary; `T2` descriptive statistics; `T3` conclusion by version matrix; `T4` decision log; `T5` threats to validity.

Figure rules: matplotlib only, colour-blind-safe palette, labelled units, source note, a caption stating the finding, alt text in the markdown cell, readable in greyscale. No dual axes.

## 4. Engineering

- `nbformat` 4.5, runs top to bottom on Colab CPU in under 5 minutes, outputs saved in the committed file.
- Repo is private: use the local checkout, else clone with a Colab Secret named `GH_TOKEN` (never printed or stored in outputs or the Git remote URL), else stop with clear upload instructions.
- Executed through a tracked runner under `scripts/` with a Colab receipt. No Drive mount.
- Every number in prose is generated from artifacts by a cell (`IPython.display.Markdown`), and a test compares those with `data/processed/`.
- Results of any size stay in, including null and unfavourable ones.

## 5. Tests

`tests/test_notebook_contract.py`: all chapters and subchapters present and ordered; every analytical subchapter in Ch. 4-7 has the six parts; no two code cells in a row without markdown; `F1-F9` and `T1-T5` present with captions; saved outputs, no error outputs, sequential execution counts; no `2026` data values; no token, home path, or em/en dash; banned phrases absent outside the explicit "do not claim" text (`trade-weighted`, `statistically significant`, `predicts the crisis`, `first cross-domain dataset`).

## 6. References (metadata checked on Crossref, 2026-12-26; full texts not all read)

Cite only these plus sources already verified in the archive. Do not add a reference from memory.

- Simonsohn, Simmons, Nelson (2020), Specification curve analysis, Nature Human Behaviour 4(11), 1208-1214, `10.1038/s41562-020-0912-z`
- Steegen, Tuerlinckx, Gelman, Vanpaemel (2016), Increasing Transparency Through a Multiverse Analysis, Perspectives on Psychological Science 11(5), 702-712, `10.1177/1745691616658637`
- Calvo, Leiderman, Reinhart (1993), Capital Inflows and Real Exchange Rate Appreciation in Latin America: The Role of External Factors, IMF Staff Papers 40(1), 108, `10.2307/3867379`
- Kose, Otrok, Whiteman (2003), International Business Cycles: World, Region, and Country-Specific Factors, American Economic Review 93(4), 1216-1239, `10.1257/000282803769206278`
- Miranda-Agrippino, Rey (2020), U.S. Monetary Policy and the Global Financial Cycle, Review of Economic Studies 87(6), 2754-2776, `10.1093/restud/rdaa019`
- Schularick, Taylor (2012), Credit Booms Gone Bust, American Economic Review 102(2), 1029-1061, `10.1257/aer.102.2.1029`
- Hamilton (2018), Why You Should Never Use the Hodrick-Prescott Filter, Review of Economics and Statistics 100(5), 831-843, `10.1162/rest_a_00706`
- Orphanides, van Norden (2002), The Unreliability of Output-Gap Estimates in Real Time, Review of Economics and Statistics 84(4), 569-583, `10.1162/003465302760556422`
- Croushore, Stark (2001), A real-time data set for macroeconomists, Journal of Econometrics 105(1), 111-130, `10.1016/S0304-4076(01)00072-0`
- Granger, Newbold (1974), Spurious regressions in econometrics, Journal of Econometrics 2(2), 111-120, `10.1016/0304-4076(74)90034-7`
- Phillips (1986), Understanding spurious regressions in econometrics, Journal of Econometrics 33(3), 311-340, `10.1016/0304-4076(86)90001-1`
- Newey, West (1987), A Simple, Positive Semi-Definite, Heteroskedasticity and Autocorrelation Consistent Covariance Matrix, Econometrica 55(3), 703, `10.2307/1913610`
- Kunsch (1989), The Jackknife and the Bootstrap for General Stationary Observations, Annals of Statistics 17(3), 1217-1241, `10.1214/aos/1176347265`
- Gromping (2006), Relative Importance for Linear Regression in R: The Package relaimpo, Journal of Statistical Software 17(1), `10.18637/jss.v017.i01`
- Rule et al. (2019), Ten simple rules for writing and sharing computational analyses in Jupyter Notebooks, PLOS Computational Biology 15(7), e1007007, `10.1371/journal.pcbi.1007007`

## 7. Clarifications after the Round 1 audit (2026-12-27)

Sections 1-6 stay as written. These rules make them testable.

1. **Results are generated at run time.** Any number that exists in `data/processed/` and is stated as a result must be rendered by a cell from the artifact. This covers the abstract, captions, alt text, `T5`, and Section 8.3.
2. **Archive quotations may be static, if cited and tested.** Numbers that exist only in earlier archive audits (`A01-A32`, `K01-K22`) may stay in markdown when the same line or table row names the source ID. A test must compare them with the archive registry.
3. **Design constants may be static** (thresholds, weights, window lengths, DOIs, dates).
4. **No false self-description.** The notebook may not claim "zero hand-typed numbers" unless a test proves it. Preferred wording: "Results are rendered from saved artifacts at run time; numbers quoted from earlier audits are cited by ID."
5. **`RQ4` follows Amendment `A2`:** same-release reproducibility check, revision question still open.
6. **Lock status is stated per item.** `RQ1-RQ4` were worded on 2026-12-26, after the `B14`, `B05`, and `B07` results were known. The 9-version grid definitions were locked before computation in the `B07` plan, as a sensitivity analysis outside its main verdict, and that plan was not blind. Only the `B11` and `B08` rules were pre-registered before their estimates.
