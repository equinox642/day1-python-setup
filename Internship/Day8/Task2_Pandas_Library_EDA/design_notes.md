# Design notes

- The input CSV is intentionally inconsistent: mixed date formats, whitespace, duplicate or blank loan IDs, missing borrower/title/category values, and invalid or negative fine fields.
- `clean_records` copies the input, normalizes text, drops unusable IDs and duplicate loans, removes records without a valid checkout date, fills missing descriptive values, and coerces invalid or negative numeric values to zero.
- The audit JSON records the input/output sizes, removed rows, and selected missing-value counts so cleaning decisions can be reviewed.
- Category analytics group loans, unique members, return rate, average lateness, and total fines. Monthly analytics group checkouts, returned loans, and fine totals.
- Settings are read from JSON and can be overridden with environment variables, keeping local and CI paths out of source code.
- Tests cover empty, wrong-type, missing-column, large, null, duplicate, invalid-date, and invalid-number inputs, plus output creation and grouped results.
