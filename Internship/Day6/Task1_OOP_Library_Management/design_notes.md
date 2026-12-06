# Design Notes

## Class structure

- `LibraryItem` is the abstract parent for inventory records and owns shared title, ID, and checkout state.
- `Book` and `Magazine` extend `LibraryItem` with type-specific fields and descriptions.
- `LibraryMember` stores a borrower's ID, name, and read-only view of borrowed item IDs.
- `Library` owns the item and member indexes and coordinates registration, search, checkout, return, and inventory reports.

## Input and error handling

Text fields are trimmed, must not be empty, and have length limits. IDs must be strings. Counts and issue numbers must be integers; booleans are rejected even though Python treats them as integers. The library has a configurable item limit. Custom exceptions distinguish invalid input, duplicate records, missing records, unavailable items, and capacity errors.

## Invariants

- Item IDs and member IDs are unique within a library.
- An item can have at most one borrower.
- Only the member who borrowed an item can return it.
- Checked-out items cannot be removed.
- The member's borrowed-item set and the item's borrower state are updated together through `Library` operations.

The inventory is in memory for this beginner project. A database can be added later without changing the item hierarchy.
