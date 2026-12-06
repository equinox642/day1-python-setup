"""Validated library operations that work with a SQLAlchemy Session."""

from sqlalchemy import select
from sqlalchemy.orm import Session

from models import Book, Category, Member


class LibraryError(Exception):
    """Base class for expected library service errors."""


class InvalidInputError(LibraryError, ValueError):
    """Raised when a field or identifier is invalid."""


class RecordNotFoundError(LibraryError, LookupError):
    """Raised when a requested library record does not exist."""


class DuplicateRecordError(LibraryError, ValueError):
    """Raised when a unique library record already exists."""


class BookUnavailableError(LibraryError):
    """Raised when a book cannot be checked out or returned by this member."""


def _text(value: object, field: str, limit: int) -> str:
    if not isinstance(value, str):
        raise TypeError(f"{field} must be a string.")
    value = value.strip()
    if not value:
        raise InvalidInputError(f"{field} cannot be empty.")
    if len(value) > limit:
        raise InvalidInputError(f"{field} cannot exceed {limit} characters.")
    return value


def _positive_id(value: object, field: str) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        raise TypeError(f"{field} must be an integer.")
    if value <= 0:
        raise InvalidInputError(f"{field} must be greater than zero.")
    return value


def create_category(session: Session, name: str) -> Category:
    name = _text(name, "category name", 80)
    existing = session.scalar(select(Category).where(Category.name == name))
    if existing is not None:
        raise DuplicateRecordError(f"Category '{name}' already exists.")
    category = Category(name=name)
    session.add(category)
    session.flush()
    return category


def create_member(session: Session, full_name: str, email: str) -> Member:
    full_name = _text(full_name, "full_name", 120)
    email = _text(email, "email", 254).casefold()
    if "@" not in email or email.startswith("@") or email.endswith("@") or "." not in email.rsplit("@", 1)[-1]:
        raise InvalidInputError("email must be a valid email address.")
    existing = session.scalar(select(Member).where(Member.email == email))
    if existing is not None:
        raise DuplicateRecordError(f"Member email '{email}' is already registered.")
    member = Member(full_name=full_name, email=email)
    session.add(member)
    session.flush()
    return member


def add_book(
    session: Session,
    title: str,
    author: str,
    isbn: str,
    category_id: int,
) -> Book:
    title = _text(title, "title", 200)
    author = _text(author, "author", 120)
    isbn = _text(isbn, "isbn", 32)
    category_id = _positive_id(category_id, "category_id")
    category = session.get(Category, category_id)
    if category is None:
        raise RecordNotFoundError(f"Category {category_id} was not found.")
    existing = session.scalar(select(Book).where(Book.isbn == isbn))
    if existing is not None:
        raise DuplicateRecordError(f"Book ISBN '{isbn}' already exists.")
    book = Book(title=title, author=author, isbn=isbn, category=category)
    session.add(book)
    session.flush()
    return book


def checkout_book(session: Session, book_id: int, member_id: int) -> Book:
    book_id = _positive_id(book_id, "book_id")
    member_id = _positive_id(member_id, "member_id")
    book = session.get(Book, book_id)
    if book is None:
        raise RecordNotFoundError(f"Book {book_id} was not found.")
    member = session.get(Member, member_id)
    if member is None:
        raise RecordNotFoundError(f"Member {member_id} was not found.")
    if book.borrower is not None:
        raise BookUnavailableError(f"'{book.title}' is already checked out.")
    book.borrower = member
    session.flush()
    return book


def return_book(session: Session, book_id: int, member_id: int) -> Book:
    book_id = _positive_id(book_id, "book_id")
    member_id = _positive_id(member_id, "member_id")
    book = session.get(Book, book_id)
    if book is None:
        raise RecordNotFoundError(f"Book {book_id} was not found.")
    member = session.get(Member, member_id)
    if member is None:
        raise RecordNotFoundError(f"Member {member_id} was not found.")
    if book.borrower is None:
        raise BookUnavailableError(f"'{book.title}' is not checked out.")
    if book.borrower.id != member.id:
        raise BookUnavailableError("Only the member who checked out this book can return it.")
    book.borrower = None
    session.flush()
    return book
