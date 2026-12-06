"""Validated OOP inventory model for a small library."""

from abc import ABC, abstractmethod
from collections import Counter


MAX_TEXT_LENGTH = 250
MAX_IDENTIFIER_LENGTH = 64
MAX_LIBRARY_CAPACITY = 1_000_000


class LibraryError(Exception):
    """Base class for expected library operation errors."""


class InvalidInputError(LibraryError, ValueError):
    """Raised when a value is the right type but outside allowed limits."""


class DuplicateRecordError(LibraryError, ValueError):
    """Raised when an item or member ID is already registered."""


class RecordNotFoundError(LibraryError, LookupError):
    """Raised when an item or member cannot be found by ID."""


class ItemUnavailableError(LibraryError):
    """Raised when a checkout or return is not allowed in the current state."""


class LibraryCapacityError(LibraryError):
    """Raised when adding an item would exceed the configured inventory size."""


def _validated_text(value: object, field_name: str, max_length: int = MAX_TEXT_LENGTH) -> str:
    if not isinstance(value, str):
        raise TypeError(f"{field_name} must be a string.")
    cleaned = value.strip()
    if not cleaned:
        raise InvalidInputError(f"{field_name} cannot be empty.")
    if len(cleaned) > max_length:
        raise InvalidInputError(f"{field_name} must be at most {max_length} characters.")
    return cleaned


class LibraryItem(ABC):
    """Common inventory fields and borrowing state for all library materials."""

    def __init__(self, item_id: str, title: str) -> None:
        self.item_id = _validated_text(item_id, "item_id", MAX_IDENTIFIER_LENGTH)
        self.title = _validated_text(title, "title", MAX_TEXT_LENGTH)
        self._borrower_id: str | None = None

    @property
    def is_checked_out(self) -> bool:
        return self._borrower_id is not None

    @abstractmethod
    def description(self) -> str:
        """Return a description containing details specific to this item type."""

    def _checkout_to(self, member_id: str) -> None:
        if self.is_checked_out:
            raise ItemUnavailableError(f'"{self.title}" is already checked out.')
        self._borrower_id = member_id

    def _check_in_from(self, member_id: str) -> None:
        if not self.is_checked_out:
            raise ItemUnavailableError(f'"{self.title}" is already available.')
        if self._borrower_id != member_id:
            raise ItemUnavailableError("Only the member who checked out this item can return it.")
        self._borrower_id = None


class Book(LibraryItem):
    def __init__(self, item_id: str, title: str, author: str, isbn: str) -> None:
        super().__init__(item_id, title)
        self.author = _validated_text(author, "author", MAX_TEXT_LENGTH)
        self.isbn = _validated_text(isbn, "isbn", 20)

    def description(self) -> str:
        return f'Book: "{self.title}" by {self.author} (ISBN: {self.isbn})'


class Magazine(LibraryItem):
    def __init__(self, item_id: str, title: str, issue_number: int) -> None:
        super().__init__(item_id, title)
        if isinstance(issue_number, bool) or not isinstance(issue_number, int):
            raise TypeError("issue_number must be an integer.")
        if issue_number <= 0:
            raise InvalidInputError("issue_number must be greater than zero.")
        self.issue_number = issue_number

    def description(self) -> str:
        return f'Magazine: "{self.title}", issue #{self.issue_number}'


class LibraryMember:
    """A registered borrower and the IDs of items currently borrowed."""

    def __init__(self, member_id: str, name: str) -> None:
        self.member_id = _validated_text(member_id, "member_id", MAX_IDENTIFIER_LENGTH)
        self.name = _validated_text(name, "name", MAX_TEXT_LENGTH)
        self._borrowed_item_ids: set[str] = set()

    @property
    def borrowed_item_ids(self) -> frozenset[str]:
        return frozenset(self._borrowed_item_ids)


class Library:
    """In-memory inventory with validated membership and checkout operations."""

    def __init__(self, name: str, max_items: int = 10_000) -> None:
        self.name = _validated_text(name, "library name", 100)
        if isinstance(max_items, bool) or not isinstance(max_items, int):
            raise TypeError("max_items must be an integer.")
        if max_items <= 0 or max_items > MAX_LIBRARY_CAPACITY:
            raise InvalidInputError(f"max_items must be between 1 and {MAX_LIBRARY_CAPACITY}.")
        self.max_items = max_items
        self._items: dict[str, LibraryItem] = {}
        self._members: dict[str, LibraryMember] = {}

    def add_item(self, item: LibraryItem) -> None:
        if not isinstance(item, LibraryItem):
            raise TypeError("item must be a LibraryItem, such as Book or Magazine.")
        if item.item_id in self._items:
            raise DuplicateRecordError(f"An item with ID {item.item_id} already exists.")
        if len(self._items) >= self.max_items:
            raise LibraryCapacityError(f"The library limit of {self.max_items} items has been reached.")
        self._items[item.item_id] = item

    def register_member(self, member: LibraryMember) -> None:
        if not isinstance(member, LibraryMember):
            raise TypeError("member must be a LibraryMember.")
        if member.member_id in self._members:
            raise DuplicateRecordError(f"A member with ID {member.member_id} already exists.")
        self._members[member.member_id] = member

    def find_item(self, item_id: str) -> LibraryItem:
        key = _validated_text(item_id, "item_id", MAX_IDENTIFIER_LENGTH)
        try:
            return self._items[key]
        except KeyError as error:
            raise RecordNotFoundError(f"No item found with ID {key}.") from error

    def find_member(self, member_id: str) -> LibraryMember:
        key = _validated_text(member_id, "member_id", MAX_IDENTIFIER_LENGTH)
        try:
            return self._members[key]
        except KeyError as error:
            raise RecordNotFoundError(f"No member found with ID {key}.") from error

    def check_out(self, item_id: str, member_id: str) -> LibraryItem:
        item = self.find_item(item_id)
        member = self.find_member(member_id)
        item._checkout_to(member.member_id)
        member._borrowed_item_ids.add(item.item_id)
        return item

    def check_in(self, item_id: str, member_id: str) -> LibraryItem:
        item = self.find_item(item_id)
        member = self.find_member(member_id)
        item._check_in_from(member.member_id)
        member._borrowed_item_ids.remove(item.item_id)
        return item

    def remove_item(self, item_id: str) -> LibraryItem:
        item = self.find_item(item_id)
        if item.is_checked_out:
            raise ItemUnavailableError("A checked-out item cannot be removed from inventory.")
        return self._items.pop(item.item_id)

    def list_items(self, available_only: bool = False) -> list[LibraryItem]:
        if not isinstance(available_only, bool):
            raise TypeError("available_only must be a boolean.")
        items = list(self._items.values())
        if available_only:
            return [item for item in items if not item.is_checked_out]
        return items

    def search(self, query: str) -> list[LibraryItem]:
        normalized_query = _validated_text(query, "query").casefold()
        return [
            item
            for item in self._items.values()
            if normalized_query in item.title.casefold() or normalized_query in item.description().casefold()
        ]

    def inventory_report(self) -> dict:
        type_counts = Counter(type(item).__name__ for item in self._items.values())
        checked_out = sum(item.is_checked_out for item in self._items.values())
        return {
            "library": self.name,
            "total_items": len(self._items),
            "available_items": len(self._items) - checked_out,
            "checked_out_items": checked_out,
            "items_by_type": dict(sorted(type_counts.items())),
            "registered_members": len(self._members),
        }


def main() -> None:
    library = Library("Community Library")
    library.register_member(LibraryMember("M-1", "Alex Reader"))
    library.add_item(Book("B-1", "The Hobbit", "J. R. R. Tolkien", "978-0547928227"))
    library.add_item(Magazine("M-1", "Science Monthly", 42))
    library.check_out("B-1", "M-1")
    print(library.inventory_report())


if __name__ == "__main__":
    main()
