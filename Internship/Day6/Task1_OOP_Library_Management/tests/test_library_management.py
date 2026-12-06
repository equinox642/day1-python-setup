import pytest

from library_management import (
    Book,
    DuplicateRecordError,
    InvalidInputError,
    ItemUnavailableError,
    Library,
    LibraryCapacityError,
    LibraryItem,
    LibraryMember,
    Magazine,
    RecordNotFoundError,
)


def test_empty_library_report_and_search():
    library = Library("Small Library")

    assert library.list_items() == []
    assert library.list_items(available_only=True) == []
    assert library.search("book") == []
    assert library.inventory_report() == {
        "library": "Small Library",
        "total_items": 0,
        "available_items": 0,
        "checked_out_items": 0,
        "items_by_type": {},
        "registered_members": 0,
    }


@pytest.mark.parametrize("value", ["", "   "])
def test_empty_text_fields_are_rejected(value):
    with pytest.raises(InvalidInputError):
        Book("B-1", value, "Author", "ISBN-1")


@pytest.mark.parametrize("value", [None, 123, [], {}])
def test_wrong_type_text_fields_are_rejected(value):
    with pytest.raises(TypeError):
        Library(value)


def test_very_long_identifier_and_title_are_rejected():
    with pytest.raises(InvalidInputError, match="item_id"):
        Book("I" * 65, "Valid title", "Author", "ISBN-1")
    with pytest.raises(InvalidInputError, match="title"):
        Book("B-1", "T" * 251, "Author", "ISBN-1")


@pytest.mark.parametrize("value", [0, -1, 1_000_001])
def test_library_rejects_invalid_capacity(value):
    with pytest.raises(InvalidInputError):
        Library("Library", max_items=value)


@pytest.mark.parametrize("value", [True, 2.5, "10"])
def test_library_rejects_non_integer_capacity(value):
    with pytest.raises(TypeError):
        Library("Library", max_items=value)


def test_magazine_validates_issue_number():
    for value in (0, -3):
        with pytest.raises(InvalidInputError):
            Magazine("M-1", "Magazine", value)
    for value in (True, "3", 2.5):
        with pytest.raises(TypeError):
            Magazine("M-1", "Magazine", value)


def test_abstract_item_cannot_be_instantiated():
    with pytest.raises(TypeError):
        LibraryItem("X-1", "Unknown")


def test_book_and_magazine_descriptions():
    book = Book("B-1", "Dune", "Frank Herbert", "9780441013593")
    magazine = Magazine("M-1", "Science Monthly", 42)

    assert "Frank Herbert" in book.description()
    assert "9780441013593" in book.description()
    assert "issue #42" in magazine.description()


def test_registration_and_item_add_reject_wrong_types():
    library = Library("Library")
    with pytest.raises(TypeError):
        library.add_item("Book")
    with pytest.raises(TypeError):
        library.register_member({"member_id": "M-1"})


def test_duplicate_item_and_member_ids_are_rejected():
    library = Library("Library")
    library.add_item(Book("B-1", "First", "Author", "ISBN-1"))
    library.register_member(LibraryMember("M-1", "Reader"))

    with pytest.raises(DuplicateRecordError):
        library.add_item(Book("B-1", "Second", "Author", "ISBN-2"))
    with pytest.raises(DuplicateRecordError):
        library.register_member(LibraryMember("M-1", "Another Reader"))


def test_capacity_is_enforced_without_losing_existing_item():
    library = Library("Library", max_items=1)
    first = Book("B-1", "First", "Author", "ISBN-1")
    library.add_item(first)

    with pytest.raises(LibraryCapacityError):
        library.add_item(Book("B-2", "Second", "Author", "ISBN-2"))
    assert library.list_items() == [first]


def test_large_inventory_can_be_added_and_searched():
    library = Library("Large Library", max_items=5_000)
    for number in range(5_000):
        library.add_item(Book(f"B-{number}", f"Book {number}", "Author", f"ISBN-{number}"))

    assert library.inventory_report()["total_items"] == 5_000
    assert library.find_item("B-4999").title == "Book 4999"
    assert len(library.search("Book 49")) == 111


def test_checkout_and_return_keep_member_and_item_state_in_sync():
    library = Library("Library")
    book = Book("B-1", "Dune", "Frank Herbert", "ISBN-1")
    member = LibraryMember("M-1", "Reader")
    library.add_item(book)
    library.register_member(member)

    library.check_out("B-1", "M-1")
    assert book.is_checked_out is True
    assert member.borrowed_item_ids == frozenset({"B-1"})
    assert library.list_items(available_only=True) == []

    library.check_in("B-1", "M-1")
    assert book.is_checked_out is False
    assert member.borrowed_item_ids == frozenset()


def test_checkout_and_return_reject_empty_wrong_and_missing_ids():
    library = Library("Library")
    library.add_item(Book("B-1", "Dune", "Frank Herbert", "ISBN-1"))
    library.register_member(LibraryMember("M-1", "Reader"))

    with pytest.raises(InvalidInputError):
        library.check_out("", "M-1")
    with pytest.raises(TypeError):
        library.check_out(1, "M-1")
    with pytest.raises(RecordNotFoundError):
        library.check_out("B-404", "M-1")
    with pytest.raises(RecordNotFoundError):
        library.check_out("B-1", "M-404")


def test_unavailable_item_and_wrong_borrower_are_rejected():
    library = Library("Library")
    library.add_item(Book("B-1", "Dune", "Frank Herbert", "ISBN-1"))
    library.register_member(LibraryMember("M-1", "Reader One"))
    library.register_member(LibraryMember("M-2", "Reader Two"))
    library.check_out("B-1", "M-1")

    with pytest.raises(ItemUnavailableError, match="already checked out"):
        library.check_out("B-1", "M-2")
    with pytest.raises(ItemUnavailableError, match="Only the member"):
        library.check_in("B-1", "M-2")
    with pytest.raises(ItemUnavailableError, match="cannot be removed"):
        library.remove_item("B-1")


def test_cannot_return_an_available_item():
    library = Library("Library")
    library.add_item(Book("B-1", "Dune", "Frank Herbert", "ISBN-1"))
    library.register_member(LibraryMember("M-1", "Reader"))

    with pytest.raises(ItemUnavailableError, match="already available"):
        library.check_in("B-1", "M-1")


def test_remove_search_and_list_input_validation():
    library = Library("Library")
    book = Book("B-1", "Dune", "Frank Herbert", "ISBN-1")
    library.add_item(book)

    assert library.search("  frank HERBERT ") == [book]
    assert library.remove_item("B-1") is book
    assert library.list_items() == []
    with pytest.raises(InvalidInputError):
        library.search("  ")
    with pytest.raises(TypeError):
        library.search(None)
    with pytest.raises(TypeError):
        library.list_items(available_only="yes")
    with pytest.raises(RecordNotFoundError):
        library.remove_item("B-404")


def test_inventory_report_counts_types_members_and_checkouts():
    library = Library("Library")
    library.add_item(Book("B-1", "Dune", "Frank Herbert", "ISBN-1"))
    library.add_item(Magazine("M-1", "Science", 1))
    library.register_member(LibraryMember("M-1", "Reader"))
    library.check_out("B-1", "M-1")

    assert library.inventory_report() == {
        "library": "Library",
        "total_items": 2,
        "available_items": 1,
        "checked_out_items": 1,
        "items_by_type": {"Book": 1, "Magazine": 1},
        "registered_members": 1,
    }


def test_main_demo_prints_report(capsys):
    import library_management

    library_management.main()
    assert "Community Library" in capsys.readouterr().out
