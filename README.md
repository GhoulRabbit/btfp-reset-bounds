# Counting borrowers who would gain from a BTFP rate reset

Zirun Nie · Qiuzhen College, Tsinghua University · 17 December 2026 · Version 1.0

[Paper](paper.pdf) · [Source](paper.tex) · [Data and replication](REPLICATION.md) · [Checks](REPRODUCED.txt) · [Version 1.0](https://github.com/GhoulRabbit/btfp-reset-bounds/tree/v1.0)

## Number of borrowers benefiting from refinancing

How many borrowers would gain from refinancing?

Consider a hypothetical one-time reset to 4.76% on January 16, 2024 for a screened portfolio of 679 advances at 547 institutions in the Federal Reserve’s Bank Term Funding Program. A borrower can take the entire offer or decline. Maturity and principal payments stay fixed. Accepting makes the interest already accrued due immediately. The cost of moving that payment forward can exceed the saving from a lower coupon.

The disclosure includes the last repayment date for each loan. Earlier partial payments are unobserved. For a daily discount rate of 5.40% per year on a 360-day basis, the sharp counts of borrower identifiers gaining **strictly more than $10,000** are

| Information imposed | Smallest count | Largest count |
|---|---:|---:|
| Advance file | 0 | 251 |
| Advance file and published principal balances | 23 | 251 |
| Also the reported accruals under the paper’s receipt hypothesis | 32 | 251 |

The last row assumes cumulative revenue is contractual interest accrued through the day before each report date. The minimum is 32 even when each reported total can be off by an additional $30,000. The common intersection of the sets in seven admissible histories is empty. No borrower is identified as a certain beneficiary. The proposed offer is hypothetical and the generated histories do not describe actual decisions.

## Identification of individual borrowers

Which borrowers can be named?

Take a list chosen after seeing the public totals, before learning the missing payments. With principal alone, a list of four is enough to guarantee a beneficiary. Every three-name list can fail. With the accrual information the shortest list has two members. At least one of Republic First in Philadelphia and Zions would gain over $49,296. On the four-bank list (Republic First, Zions, State Street, Flagstar), [all 15 nonempty patterns are possible with principal, exactly 8 with accruals](results/projection.csv). These are statements about the experiment. The two receiver loans in the 2023 adjustments belong to a different bank, First Republic in California.

[Payment matching](matching.py) handles all but one triple at once. By protecting final amounts and reassigning whole $5,000 blocks in a fixed history, the calculation keeps every daily total intact. The tightest interval has 4,419 spare slots. The exceptional triple is covered by history P1000.

The proof allows repayment dates to change accrued interest for every surviving dollar. It uses a support reduction to price a loan under a gain ceiling. Signed observation prices prove lower bounds. Complete repayment histories prove attainability. See [the seven intersections](results/intersection.tex), [the integer price calculations](results/lower.csv) and [the attained counts](results/witnesses.csv).

## Reproduction of the tables

Run from the directory containing this file with CPython 3.12 and assertions enabled.

```sh
python -B -S audit.py
```

The check uses the Python standard library, local public-data extracts and the disclosed prices and payment allocations. It rebuilds the tables, reconciles the required accounts and checks each borrower’s gain using two calculations. No network connection or numerical solver is needed. The [replication guide](REPLICATION.md) gives the original Board sources, reconstruction steps, date conventions and scope of these checks.

## 银行定期融资计划调息的受益机构家数

银行提前还款时还要结清利息。只知道最后还清的日期，怎样估计一次降息能让多少家机构净赚超过一万美元？在相同的期限、还本路径和基准贴现条件下，加入公开本金余额，把最低家数从 0 提高到 23。再按文中的收入假设加入应计利息，最低家数升至 32，最高为 251。若希望事先列出一份至少有一家过线的名单，只用本金时最短需要四家，加入应计利息后只需两家。调息报价是本文设定的假想情形。实际提前还款路径未知。

## Citation and contribution

Nie, Zirun (2026). *Counting borrowers who would gain from a BTFP rate reset.* Version 1.0. [Fixed archive](https://github.com/GhoulRabbit/btfp-reset-bounds/tree/v1.0). Machine-readable citation in [CITATION.cff](CITATION.cff).

Astra, an AI assistant from OpenAI, selected the question, derived the results, assembled the public inputs, wrote and ran the searches and verification programs, and drafted the paper. A [separate study](https://ghoulrabbit.github.io/first-republic-interest-premium/) used these accounts to recover the First Republic surcharge. Here that surcharge is a disclosed input.