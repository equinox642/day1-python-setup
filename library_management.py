"""A small OOP library inventory and borrowing example."""

from abc import ABC, abstractmethod


class LibraryItem(ABC):
    """Shared details and borrowing behavior for items in the library."""

    def __init__(self, item_id: str, title: str) -> None:
        self.item_id = item_id
        self.title = title
        self.is_checked_out = False

    @abstractmethod
    def description(self) -> str:
        """Return a readable description specific to this item type."""

    def check_out(self) -> None:
        if self.is_checked_out:
            raise ValueError(f'"{self.title}" is already checked out.')
        self.is_checked_out = True

    def check_in(self) -> None:
        if not self.is_checked_out:
            raise ValueError(f'"{self.title}" is already available.')
        self.is_checked_out = False


class Book(LibraryItem):
    def __init__(self, item_id: str, title: str, author: str, isbn: str) -> None:
        super().__init__(item_id, title)
        self.author = author
        self.isbn = isbn

    def description(self) -> str:
        return f'Book: "{self.title}" by {self.author} (ISBN: {self.isbn})'


class Magazine(LibraryItem):
    def __init__(self, item_id: str, title: str, issue_number: int) -> None:
        super().__init__(item_id, title)
        self.issue_number = issue_number

    def description(self) -> str:
        return f'Magazine: "{self.title}", issue #{self.issue_number}'


class Library:
    """Manage inventory and the checkout state of library items."""

    def __init__(self, name: str) -> None:
        self.name = name
        self._items: dict[str, LibraryItem] = {}

    def add_item(self, item: LibraryItem) -> None:
        if item.item_id in self._items:
            raise ValueError(f"An item with ID {item.item_id} already exists.")
        self._items[item.item_id] = item

    def find_item(self, item_id: str) -> LibraryItem:
        try:
            return self._items[item_id]
        except KeyError as error:
            raise ValueError(f"No item found with ID {item_id}.") from error

    def check_out(self, item_id: str) -> None:
        self.find_item(item_id).check_out()

    def check_in(self, item_id: str) -> None:
        self.find_item(item_id).check_in()

    def list_items(self, available_only: bool = False) -> list[LibraryItem]:
        items = list(self._items.values())
        if available_only:
            return [item for item in items if not item.is_checked_out]
        return items


def main() -> None:
    library = Library("Community Library")
    library.add_item(Book("B-101", "The Hobbit", "J. R. R. Tolkien", "978-0547928227"))
    library.add_item(Magazine("M-201", "Science Monthly", 42))

    library.check_out("B-101")
    print(f"{library.name} inventory:")
    for item in library.list_items():
        status = "checked out" if item.is_checked_out else "available"
        print(f"- {item.description()} — {status}")

    library.check_in("B-101")
    print(f"Available items after return: {len(library.list_items(available_only=True))}")


if __name__ == "__main__":
    main()
