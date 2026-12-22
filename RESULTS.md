# Accuracy results

Tested December 21, 2026, at commit `3a6c5a1` with `claude-haiku-5-5`.

| Measure | Simple rules, practice set | Claude, practice set | Claude, final test |
|---|---|---|---|
| Fully correct | 32/40 | 40/40 | 20/20 |
| Messy orders correct | 2/10 | 10/10 | 5/5 |
| Wrong orders approved automatically | 0 | 0 | 0 |
| Median AI time per order | none | 1,073 ms | 957 ms |
| Estimated AI cost per order | $0 | $0.00018 | $0.00017 |

"Fully correct" means the customer, PO number, date, items, and the
approve-or-review decision were all right.

## How it was tested

- The practice set was used to compare Claude with simple rules.
- The final test set was run once, after the code was frozen.
- The full output of the final test is in `results/holdout.txt`.

## Limits

- All 60 orders are synthetic. No real customer documents were used.
- One script generated both sets, so they share the same layouts and wording.
- The final test has 20 orders. A perfect score on 20 supports a true accuracy
  of about 86% or higher (95% confidence), and only for orders like these.
- A test email found a problem the practice set missed: the email said
  "Boxes" and the catalog said "Box". It was fixed before the final test.
- The rules cannot catch a believable misreading, such as 16 read as 10.
- Only the first attachment of an email is read.

Before real use, test on a sample of the client's own past orders.
