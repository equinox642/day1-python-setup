# Design notes

- JSON records use nested `patient`, `provider`, and `schedule` objects. CSV records use flat columns. Both are normalized into one shared appointment schema.
- Only `scheduled`, `confirmed`, and `completed` records are retained. Cancelled, no-show, and unknown statuses are excluded and counted by reason.
- Required names, IDs, dates, age, and duration are validated. Age may be blank, but if present it must be an integer from 0 to 120. Duration must be from 1 to 480 minutes.
- Dates accept ISO and common slash/dash forms and are emitted as `YYYY-MM-DD`. Text is trimmed; department names use title case.
- Duplicate appointment IDs across either input source are kept once, with the JSON record taking precedence because JSON rows are processed first.
- The audit records counts by source, status, department, rejection reason, and elapsed runtime. It is saved alongside filtered JSON and CSV outputs.
- Tests cover empty, wrong-type, malformed, duplicate, missing, invalid, and large inputs, configuration overrides, and the end-to-end report-writing flow.
