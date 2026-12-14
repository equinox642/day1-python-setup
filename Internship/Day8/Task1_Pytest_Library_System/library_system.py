"""Object-oriented, validated library inventory and checkout operations."""

from abc import ABC, abstractmethod
from collections import Counter

from settings import load_settings


class LibraryError(Exception):
    """Base class for expected library operation errors."""


class InvalidInputError(LibraryError, ValueError):
    """Raised when a value is empty or outside its allowed range."""


class DuplicateRecordError(LibraryError, ValueError):
    """Raised when an inventory or member ID already exists."""


class RecordNotFoundError(LibraryError, LookupError):
    """Raised when an inventory item or member cannot be found."""


class ItemUnavailableError(LibraryError):
    """Raised when a checkout, return, or removal is not allowed."""


def _text(value: object, field: str, limit: int = 250) -> str:
    if not isinstance(value, str):
        raise TypeError(f"{field} must be a string.")
    value = value.strip()
    if not value:
        raise InvalidInputError(f"{field} cannot be empty.")
    if len(value) > limit:
        raise InvalidInputError(f"{field} cannot exceed {limit} characters.")
    return value


class LibraryItem(ABC):
    """Base type for borrowable library materials."""

    def __init__(self, item_id: str, title: str) -> None:
        self.item_id = _text(item_id, "item_id", 64)
        self.title = _text(title, "title")
        self._borrower_id: str | None = None

    @property
    def is_checked_out(self) -> bool:
        return self._borrower_id is not None

    @abstractmethod
    def description(self) -> str:
        """Describe the item, including its subtype details."""


class Book(LibraryItem):
    def __init__(self, item_id: str, title: str, author: str, isbn: str) -> None:
        super().__init__(item_id, title)
        self.author = _text(author, "author")
        self.isbn = _text(isbn, "isbn", 20)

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
    """A registered library borrower."""

    def __init__(self, member_id: str, name: str) -> None:
        self.member_id = _text(member_id, "member_id", 64)
        self.name = _text(name, "name")
        self._borrowed: set[str] = set()

    @property
    def borrowed_item_ids(self) -> frozenset[str]:
        return frozenset(self._borrowed)


class Library:
    """Inventory manager with validated membership and borrowing rules."""

    def __init__(self, name: str | None = None, max_items: int | None = None) -> None:
        settings = load_settings()
        self.name = _text(name if name is not None else settings.library_name, "library name", 100)
        capacity = max_items if max_items is not None else settings.max_items
        if isinstance(capacity, bool) or not isinstance(capacity, int):
            raise TypeError("max_items must be an integer.")
        if not 1 <= capacity <= 1_000_000:
            raise InvalidInputError("max_items must be between 1 and 1000000.")
        self.max_items = capacity
        self._items: dict[str, LibraryItem] = {}
        self._members: dict[str, LibraryMember] = {}

    def add_item(self, item: LibraryItem) -> None:
        if not isinstance(item, LibraryItem):
            raise TypeError("item must be a LibraryItem.")
        if item.item_id in self._items:
            raise DuplicateRecordError(f"Item ID {item.item_id} already exists.")
        if len(self._items) >= self.max_items:
            raise InvalidInputError("Library inventory capacity has been reached.")
        self._items[item.item_id] = item

    def register_member(self, member: LibraryMember) -> None:
        if not isinstance(member, LibraryMember):
            raise TypeError("member must be a LibraryMember.")
        if member.member_id in self._members:
            raise DuplicateRecordError(f"Member ID {member.member_id} already exists.")
        self._members[member.member_id] = member

    def find_item(self, item_id: str) -> LibraryItem:
        key = _text(item_id, "item_id", 64)
        try:
            return self._items[key]
        except KeyError as error:
            raise RecordNotFoundError(f"No item found with ID {key}.") from error

    def find_member(self, member_id: str) -> LibraryMember:
        key = _text(member_id, "member_id", 64)
        try:
            return self._members[key]
        except KeyError as error:
            raise RecordNotFoundError(f"No member found with ID {key}.") from error

    def check_out(self, item_id: str, member_id: str) -> LibraryItem:
        item, member = self.find_item(item_id), self.find_member(member_id)
        if item.is_checked_out:
            raise ItemUnavailableError(f'"{item.title}" is already checked out.')
        item._borrower_id = member.member_id
        member._borrowed.add(item.item_id)
        return item

    def check_in(self, item_id: str, member_id: str) -> LibraryItem:
        item, member = self.find_item(item_id), self.find_member(member_id)
        if not item.is_checked_out:
            raise ItemUnavailableError(f'"{item.title}" is already available.')
        if item._borrower_id != member.member_id:
            raise ItemUnavailableError("Only the borrower can return this item.")
        item._borrower_id = None
        member._borrowed.remove(item.item_id)
        return item

    def remove_item(self, item_id: str) -> LibraryItem:
        item = self.find_item(item_id)
        if item.is_checked_out:
            raise ItemUnavailableError("A checked-out item cannot be removed.")
        return self._items.pop(item.item_id)

    def list_items(self, available_only: bool = False) -> list[LibraryItem]:
        if not isinstance(available_only, bool):
            raise TypeError("available_only must be a boolean.")
        items = list(self._items.values())
        return [item for item in items if not item.is_checked_out] if available_only else items

    def search(self, query: str) -> list[LibraryItem]:
        needle = _text(query, "query").casefold()
        return [item for item in self._items.values()
                if needle in item.title.casefold() or needle in item.description().casefold()]

    def inventory_report(self) -> dict[str, object]:
        counts = Counter(type(item).__name__ for item in self._items.values())
        borrowed = sum(item.is_checked_out for item in self._items.values())
        return {
            "library": self.name,
            "total_items": len(self._items),
            "available_items": len(self._items) - borrowed,
            "checked_out_items": borrowed,
            "items_by_type": dict(sorted(counts.items())),
            "registered_members": len(self._members),
        }


def main() -> None:
    library = Library()
    library.register_member(LibraryMember("M-1", "Alex Reader"))
    library.add_item(Book("B-1", "The Hobbit", "J. R. R. Tolkien", "978-0547928227"))
    library.add_item(Magazine("MAG-1", "Science Monthly", 42))
    print(library.inventory_report())


if __name__ == "__main__":
    main()
