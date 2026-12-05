import pytest

from library_management import Book, Library, LibraryItem, Magazine


def test_item_types_describe_their_details():
    book = Book("B1", "Pride and Prejudice", "Jane Austen", "123")
    magazine = Magazine("M1", "Science Monthly", 42)

    assert "Jane Austen" in book.description()
    assert "123" in book.description()
    assert "issue #42" in magazine.description()


def test_abstract_library_item_cannot_be_created_directly():
    with pytest.raises(TypeError):
        LibraryItem("X", "Unknown")


def test_checkout_and_checkin_update_availability():
    book = Book("B1", "A Book", "An Author", "123")

    book.check_out()
    assert book.is_checked_out is True
    book.check_in()
    assert book.is_checked_out is False


@pytest.mark.parametrize("operation", ["check_out", "check_in"])
def test_repeating_checkout_or_checkin_is_rejected(operation):
    book = Book("B1", "A Book", "An Author", "123")
    if operation == "check_out":
        book.check_out()
    with pytest.raises(ValueError):
        getattr(book, operation)()


def test_library_add_find_and_filter_available_items():
    library = Library("Town Library")
    book = Book("B1", "A Book", "An Author", "123")
    magazine = Magazine("M1", "A Magazine", 1)
    library.add_item(book)
    library.add_item(magazine)
    library.check_out("B1")

    assert library.find_item("M1") is magazine
    assert library.list_items() == [book, magazine]
    assert library.list_items(available_only=True) == [magazine]


def test_library_rejects_duplicate_and_unknown_ids():
    library = Library("Town Library")
    library.add_item(Book("B1", "A Book", "An Author", "123"))

    with pytest.raises(ValueError, match="already exists"):
        library.add_item(Book("B1", "Another Book", "Another Author", "456"))
    with pytest.raises(ValueError, match="No item found"):
        library.find_item("missing")
    with pytest.raises(ValueError, match="No item found"):
        library.check_out("missing")


def test_main_demo_prints_inventory(capsys):
    import library_management

    library_management.main()
    output = capsys.readouterr().out
    assert "Community Library inventory" in output
    assert "Available items after return: 2" in output
