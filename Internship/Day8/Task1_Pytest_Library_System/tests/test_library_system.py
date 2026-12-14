import pytest

from library_system import (
    Book, DuplicateRecordError, InvalidInputError, ItemUnavailableError,
    Library, LibraryItem, LibraryMember, Magazine, RecordNotFoundError,
)


def setup_library(capacity=20):
    library = Library("Test Library", capacity)
    member = LibraryMember("M-1", "Alex Reader")
    book = Book("B-1", "Dune", "Frank Herbert", "ISBN-1")
    library.register_member(member)
    library.add_item(book)
    return library, member, book


def test_empty_inventory_and_report():
    library = Library("Empty Library")
    assert library.list_items() == []
    assert library.list_items(available_only=True) == []
    assert library.search("book") == []
    assert library.inventory_report() == {
        "library": "Empty Library", "total_items": 0, "available_items": 0,
        "checked_out_items": 0, "items_by_type": {}, "registered_members": 0,
    }


@pytest.mark.parametrize("bad", [123, [], {}])
def test_library_rejects_wrong_type_name(bad):
    with pytest.raises(TypeError):
        Library(bad)


@pytest.mark.parametrize("bad", ["", "   ", "x" * 251])
def test_item_rejects_empty_or_oversized_title(bad):
    with pytest.raises(InvalidInputError):
        Book("B-1", bad, "Author", "ISBN-1")


@pytest.mark.parametrize("bad", [None, 1, False, []])
def test_text_fields_reject_wrong_types(bad):
    with pytest.raises(TypeError):
        Book("B-1", "Title", bad, "ISBN")
    with pytest.raises(TypeError):
        LibraryMember("M-1", bad)


def test_long_identifiers_and_invalid_magazine_issues():
    with pytest.raises(InvalidInputError):
        Book("B" * 65, "Title", "Author", "ISBN")
    for issue in (0, -1):
        with pytest.raises(InvalidInputError):
            Magazine("MAG", "Title", issue)
    for issue in (True, "2", 2.5):
        with pytest.raises(TypeError):
            Magazine("MAG", "Title", issue)


def test_abstract_item_and_descriptions():
    with pytest.raises(TypeError):
        LibraryItem("X", "Unknown")
    assert "Frank Herbert" in Book("B", "Dune", "Frank Herbert", "ISBN").description()
    assert "issue #3" in Magazine("M", "Science", 3).description()


def test_rejects_wrong_objects_and_duplicate_ids():
    library = Library("Library")
    with pytest.raises(TypeError):
        library.add_item("book")
    with pytest.raises(TypeError):
        library.register_member({})
    library.add_item(Book("B-1", "Dune", "Author", "ISBN-1"))
    library.register_member(LibraryMember("M-1", "Reader"))
    with pytest.raises(DuplicateRecordError):
        library.add_item(Book("B-1", "Other", "Author", "ISBN-2"))
    with pytest.raises(DuplicateRecordError):
        library.register_member(LibraryMember("M-1", "Other"))


def test_capacity_boundary_and_large_inventory():
    library = Library("Tiny", 1)
    library.add_item(Book("B-1", "One", "Author", "ISBN-1"))
    with pytest.raises(InvalidInputError, match="capacity"):
        library.add_item(Book("B-2", "Two", "Author", "ISBN-2"))
    large = Library("Large", 2000)
    for number in range(2000):
        large.add_item(Book(f"B-{number}", f"Book {number}", "Author", f"I-{number}"))
    assert large.inventory_report()["total_items"] == 2000
    assert large.find_item("B-1999").title == "Book 1999"
    assert len(large.search("Book 19")) == 111


def test_checkout_return_and_state_consistency():
    library, member, book = setup_library()
    library.check_out(book.item_id, member.member_id)
    assert book.is_checked_out
    assert member.borrowed_item_ids == frozenset({"B-1"})
    assert library.list_items(available_only=True) == []
    library.check_in(book.item_id, member.member_id)
    assert not book.is_checked_out
    assert member.borrowed_item_ids == frozenset()


def test_checkout_rejects_missing_or_unavailable_records():
    library, _, book = setup_library()
    with pytest.raises(RecordNotFoundError):
        library.check_out("missing", "M-1")
    with pytest.raises(RecordNotFoundError):
        library.check_out("B-1", "missing")
    library.check_out("B-1", "M-1")
    library.register_member(LibraryMember("M-2", "Second Reader"))
    with pytest.raises(ItemUnavailableError):
        library.check_out("B-1", "M-2")
    with pytest.raises(ItemUnavailableError):
        library.check_in("B-1", "M-2")
    with pytest.raises(ItemUnavailableError):
        library.remove_item(book.item_id)


def test_return_available_item_and_removal():
    library, _, book = setup_library()
    with pytest.raises(ItemUnavailableError, match="available"):
        library.check_in(book.item_id, "M-1")
    assert library.remove_item(book.item_id) is book
    with pytest.raises(RecordNotFoundError):
        library.find_item(book.item_id)


def test_search_validation_and_inventory_counts():
    library, member, book = setup_library()
    magazine = Magazine("MAG-1", "Science Monthly", 42)
    library.add_item(magazine)
    assert library.search("  frank HERBERT ") == [book]
    with pytest.raises(InvalidInputError):
        library.search(" ")
    with pytest.raises(TypeError):
        library.list_items("yes")
    library.check_out(book.item_id, member.member_id)
    assert library.inventory_report() == {
        "library": "Test Library", "total_items": 2, "available_items": 1,
        "checked_out_items": 1, "items_by_type": {"Book": 1, "Magazine": 1},
        "registered_members": 1,
    }


def test_main_demo(capsys):
    import library_system
    library_system.main()
    assert "Community Library" in capsys.readouterr().out
