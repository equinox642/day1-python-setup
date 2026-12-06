import pytest

from models import Book
from services import (
    BookUnavailableError,
    DuplicateRecordError,
    InvalidInputError,
    RecordNotFoundError,
    add_book,
    checkout_book,
    create_category,
    create_member,
    return_book,
)


@pytest.fixture
def library(session):
    category = create_category(session, "Science Fiction")
    member = create_member(session, "Ari Reader", "ari@example.com")
    book = add_book(session, "Dune", "Frank Herbert", "ISBN-001", category.id)
    return category, member, book


@pytest.mark.parametrize("name", ["", "   ", "x" * 81])
def test_category_rejects_empty_or_oversized_name(session, name):
    with pytest.raises(InvalidInputError):
        create_category(session, name)


def test_category_rejects_wrong_type(session):
    with pytest.raises(TypeError):
        create_category(session, 42)


def test_category_rejects_duplicate(session):
    create_category(session, "History")
    with pytest.raises(DuplicateRecordError):
        create_category(session, "History")


@pytest.mark.parametrize("email", ["bad", "@example.com", "reader@invalid"])
def test_member_rejects_invalid_email(session, email):
    with pytest.raises(InvalidInputError):
        create_member(session, "Reader", email)


def test_member_normalizes_email_and_detects_duplicate(session):
    first = create_member(session, "Reader", " Reader@Example.com ")
    assert first.email == "reader@example.com"
    with pytest.raises(DuplicateRecordError):
        create_member(session, "Another Reader", "reader@example.com")


def test_add_book_checks_category_id_type_and_existence(session):
    with pytest.raises(TypeError):
        add_book(session, "Title", "Author", "ISBN-X", "1")
    with pytest.raises(RecordNotFoundError):
        add_book(session, "Title", "Author", "ISBN-X", 1)


def test_add_book_rejects_large_and_duplicate_isbn(session, library):
    category, _, _ = library
    with pytest.raises(InvalidInputError):
        add_book(session, "Title", "Author", "I" * 33, category.id)
    with pytest.raises(DuplicateRecordError):
        add_book(session, "Another", "Author", "ISBN-001", category.id)


def test_checkout_return_and_relationships(session, library):
    category, member, book = library
    assert category.books == [book]
    assert book.category is category
    checkout_book(session, book.id, member.id)
    assert book.borrower is member
    assert member.borrowed_books == [book]
    return_book(session, book.id, member.id)
    assert book.borrower is None


def test_cannot_checkout_twice_or_return_for_wrong_member(session, library):
    _, member, book = library
    other = create_member(session, "Other Reader", "other@example.com")
    checkout_book(session, book.id, member.id)
    with pytest.raises(BookUnavailableError, match="already checked out"):
        checkout_book(session, book.id, other.id)
    with pytest.raises(BookUnavailableError, match="Only the member"):
        return_book(session, book.id, other.id)


def test_missing_records_and_unchecked_return(session, library):
    _, member, _ = library
    with pytest.raises(RecordNotFoundError):
        checkout_book(session, 999, member.id)
    with pytest.raises(RecordNotFoundError):
        checkout_book(session, 1, 999)
    book = session.query(Book).one()
    with pytest.raises(BookUnavailableError, match="not checked out"):
        return_book(session, book.id, member.id)


@pytest.mark.parametrize("value", [0, -1, True, "1", None])
def test_identifier_input_checks(session, library, value):
    _, member, _ = library
    error = InvalidInputError if value in (0, -1) else TypeError
    with pytest.raises(error):
        checkout_book(session, value, member.id)
