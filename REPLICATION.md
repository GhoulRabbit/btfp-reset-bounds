# Replication guide

## The question and the two input types

A reset of a screened portfolio is offered after ordinary payments on January 16, 2024. Principal follows the same path before and after acceptance. What is the least number of borrowers gaining more than $10,000 across paths compatible with published aggregates? It is possible to check the answer without estimating anyone’s actual payment history.

The three CSV files in [data](data) are extracts of public Federal Reserve records. The JSON files in [certificates](certificates) are proposed mathematical inputs. The observation prices there need not be optimal, and the allocations need not describe any actual bank’s choices. Their usefulness is that anyone can check an inequality against **every allowed date** and reconcile an explicit history with **each required observation**.

## Run the verification

Use a clean copy of the version linked in [CITATION.cff](CITATION.cff). The tested interpreter was CPython 3.12. No package installation, optimizer, network access or random seed is required for this step. Leave assertions enabled. From this directory run

```sh
python -B -S audit.py
```

The command regenerates the CSV and LaTeX rows in [results](results). It stops at a failed assertion. A successful run ends with `All integer bounds and all independent cash reconciliations passed.` The expected output is in [REPRODUCED.txt](REPRODUCED.txt). To repeat just the second valuation run `python -B -S replay.py`.

To rebuild the paper, run the following command three times after the audit. The reference build uses XeLaTeX from TeX Live 2024 with Times New Roman and TeX Gyre Termes Math installed. PDF creation metadata can differ even when page images match.

```sh
xelatex -no-shell-escape -halt-on-error -interaction=nonstopmode paper.tex
```

## Reconstruct the public inputs

The numerical checks accept the exact CSV versions in this repository. To reconstruct them from source, save the following Board releases in a separate directory. The H.4.1 archive is updated periodically.

1. Save the [section 11(s) BTFP workbook](https://www.federalreserve.gov/publications/files/section-11s-btfp-transaction-specific-disclosures-03-12-25.xlsx) as `btfp.xlsx`. Its SHA-256 is `15588b715493654fcfce099979b90debbb70303752c9d5499da4028f1554ea82`. Use the first sheet’s original Excel row numbering. The program reads origination (A), maturity (B), reported term (C), final payment (D), RSSD (I), principal (K) and annual rate (L). It converts dollar amounts to cents and rates to integral basis points. Each distinct RSSD is numbered by first appearance, starting at one. [loans.csv](data/loans.csv) contains those codes, not names.
2. Save the [H.4.1 download](https://www.federalreserve.gov/datadownload/Output.aspx?rel=H41&filetype=zip) as `fed.zip`. The snapshot used here has SHA-256 `0d58de73c7b49f09fd579f9dc37ba98a450ef740f9e9cd8c195e349ce3608510`. A later download may have additional weeks. The program uses the BTFP closing and weekly-average series `H0.RESPPALDK_N.WW` and `H0.RESPPALDK_XAW_N.WW` in `H41_data.xml`, from March 15, 2023 through March 12, 2025. [h41.csv](data/h41.csv) is in millions of dollars.
3. Put the 26 [section 13(3) reports](https://www.federalreserve.gov/publications/reports-to-congress-pursuant-to-section-13-3-btfp.htm) in a directory named `periodic`, using their published filenames. [reports.csv](data/reports.csv) gives every URL and PDF hash. It also includes the collateral column for checking the transcription. The price restrictions use the principal and, conditionally, accrual columns, in dollars.

The extractor uses Python’s standard library and Poppler’s `pdftotext` on the search path. Run the following, replacing the three input paths with the locations of those downloads.

```sh
python -B -S extract.py btfp.xlsx fed.zip periodic rebuilt
python -B -S -c "from pathlib import Path as P; assert all(p.read_bytes()==(P('rebuilt')/p.name).read_bytes() for p in P('data').glob('*.csv'))"
```

A changed snapshot requires checking the affected values and the relevant publication vintage. The audit checks all three frozen tables by SHA-256. The [Board FAQ](https://www.federalreserve.gov/financial-stability/files/bank-term-funding-program-faqs.pdf) gives the daily interest and repayment conventions. We model an interest payment on any principal repayment as settling the entire advance’s accrued interest. The First Republic transfer on May 1, 2023 and the 100-basis-point increase use [the Board’s disclosure](https://www.federalreserve.gov/monetarypolicy/additional-information-on-other-credit-extensions.htm). As explained in the paper, the cutoff for reported accruals is a hypothesis. The counterfactual offer, discount rate, common hurdle and $5,000 minimum on split payments are modeling choices.

## What the proof files contain

- [bounds.json](certificates/bounds.json) provides signed measurement prices, a positive denominator, and borrower multipliers. P uses 105 Wednesday levels, 105 weekly sums and 26 reported stocks. R adds 26 accrued totals. Each block is chronological. Scale the weights by the listed denominator. The units, directions of rounding, and pricing of a split are in Appendix A. P23 and R32 are for counts. PV0, PV10000, RV0 and RV10000 price positive dollar gains with the stated hurdle.
- [sensitivity.json](certificates/sensitivity.json) supplies 20 smaller price lists. Within each list the date is the origin. Triples give the Wednesday offset, the observation length (one or seven days) and a price in units of one billionth. Only observations used in the inequality are listed. The price for seven days applies to their sum. This separate calculation drops monthly restrictions and admits all calendar dates.
- [paths.json](certificates/paths.json) stores the constructed histories. Every entry of `payments` pairs a workbook row with a list of [day offset, cents] installments **before** the disclosed final date. The remaining principal pays on that final date. An omitted row pays once. Day zero is January 16, 2024. The `receipts` flag tells the checker whether to impose the 26 income restrictions. The `omit` groups in A1–A6 specify the institutions targeted for exclusion.

## From a price to a bound

[panel.py](panel.py) checks the loan file, constructs the portfolio and evaluates the shorter price lists. [accounts.py](accounts.py) accumulates the dated prices, checks the principal and accrual restrictions and evaluates the value inequalities. [counts.py](counts.py) calculates the two competing prices for each institution. A single payment can remove a previously assumed settlement, so the split computation uses the two actual endpoints and a separate expression for the interior. All divisions used in the inequality checks are directed integer divisions.

For a constructive upper bound, [history.py](history.py) works with interest periods and encloses present value between two integer multiples of $10⁻¹⁶. [replay.py](replay.py) reconstructs each day from the CSV files again, settles the bill before that day’s accrual and evaluates the present value as a fraction. At the benchmark, a dollar due on day h is worth (20000/20003)^h. [audit.py](audit.py) checks all 547 borrower values against the intervals in each history, then compares strict counts and net dollar sums. Positive nominal half-cent ties in the constructions round upward. Continuous outer bounds include rounding allowances.

The rows in [lower.csv](results/lower.csv) give exact numerators and denominators. The [institutional prices](results/bank_prices.csv) use the same denominator. [witnesses.csv](results/witnesses.csv) gives the achieved counts and dollar values, split minimum and largest discrepancies. Its weekly sum error is for seven times the reported mean. [reconciliation.csv](results/reconciliation.csv) retains the signed errors in cents for each date. Income errors in P histories are shown for comparison and have no role in their feasibility. In [benefits.csv](results/benefits.csv) the flag is computed on the exact fraction before decimal formatting. [bridges.csv](results/bridges.csv) is the separate two-advance diagnostic under an assumed intact balance.

## The shortest list

The four positions in the codes are Republic First in Philadelphia (workbook RSSD 1216321), Zions (276579), State Street (35301) and Flagstar (694904), in that order. Their integer keys in the extract are 241, 65, 68 and 1587. The extractor checks the source identifiers. Republic First of Philadelphia is distinct from the First Republic loans that enter the May 2023 adjustment. The April 2024 stock exercise imposes a hypothetical extra observation. Full source links for the two receiverships and the acquirer’s expectations are in the paper.

- In [roster.json](certificates/roster.json) the four digits select a list. For example, R1100 weights the first two banks. In [projection.csv](results/projection.csv) they indicate which banks in a feasible history clear the threshold, before rounding the displayed gains. A P or R on a history states the accounts required of the construction. Every R history also meets P. The projection is computed at the benchmark and the $10,000 hurdle.
- [roster_prices.csv](results/roster_prices.csv) reports the signed price gap J, multiplier sum, bound on the largest gain, and loss per dollar of additional receipt error. Each zero multiplier is omitted. [march.csv](results/march.csv) gives a separate check of the four-name result from three principal figures. For the triple Zions, State Street and Flagstar the checker reconstructs the implied total priced exposure from R32, uses constrained prices for just those three and unrestricted prices for everyone else, and checks that the resulting gap stays positive with $8,000 extra tolerance.
- [matching.py](matching.py) starts with P23. On each payment it keeps the remainder on division by $5,000, plus one block if available and either the remainder is positive or the payment is final. The movable blocks occupy 149,139,318 dated slots. Rows 41 and 815 are fixed. The code checks the worst triple other than the exceptional three in every interval that can gain demand. Intervals already feasible in P23 and gaining no demand need no retest. [matching.csv](results/matching.csv) retains the binding or nearest-to-binding interval for each relevant left endpoint with positive extra demand. Three example triples are matched by earliest deadline and independently replayed. The exceptional three are handled by P1000.
- The formal lower bound for lists with principal alone requires all possible triples, even those containing banks outside the example list. The interval test covers them jointly. The two lists are exact for both repayment size conventions. The archive includes all 24 original payment histories used for prices, counts, dollar values and pattern attainment.

## Discovery and scope

The original search used floating-point linear programming and iterative date choices. Appendix A describes how to search for prices and allocations. Replication here starts from the complete candidate price vectors and payment lists. The audit recalculates the proof independently of the search trajectory. No optimizer status is used to claim an endpoint. A value bracket with a residual gap is a bracket, not a point estimate. The program checks the finite inequalities and the arithmetic of the examples. The mathematical reduction and the interpretation of the disclosure are arguments in the paper.