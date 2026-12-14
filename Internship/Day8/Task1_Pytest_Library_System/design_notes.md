# Design notes

- `LibraryItem` defines shared identity and checkout state. `Book` and `Magazine` provide type-specific descriptions.
- `Library` owns the inventory and members, validates inputs, and keeps a member's borrowed IDs in sync with item state during checkout and return.
- Specific exception types distinguish invalid input, duplicates, missing records, and unavailable items.
- Settings are loaded from `config.json`; environment variables override the library name and maximum inventory size for local runs and CI.
- Tests cover empty and wrong-type inputs, text length limits, duplicate and missing IDs, checkout/return state, inventory capacity, a 2,000-item inventory, configuration errors, and environment overrides.
- CI runs pytest for pushes and pull requests. Coverage must exceed the assignment's 85% target; the HTML report is kept as a workflow artifact.
