"""Create a small sample library and print its relationship data."""

from sqlalchemy import select

from database import SessionLocal
from models import Book, Category, Member
from services import add_book, create_category, create_member


def main() -> None:
    with SessionLocal.begin() as session:
        category = session.scalar(select(Category).where(Category.name == "Fiction"))
        if category is None:
            category = create_category(session, "Fiction")

        member = session.scalar(select(Member).where(Member.email == "reader@example.com"))
        if member is None:
            member = create_member(session, "Alex Reader", "reader@example.com")

        book = session.scalar(select(Book).where(Book.isbn == "978-0441013593"))
        if book is None:
            add_book(session, "Dune", "Frank Herbert", "978-0441013593", category.id)

    with SessionLocal() as session:
        category = session.scalar(select(Category).where(Category.name == "Fiction"))
        if category is not None:
            print(f"{category.name} books:")
            for book in category.books:
                borrower = book.borrower.full_name if book.borrower else "available"
                print(f"- {book.title} by {book.author} ({borrower})")


if __name__ == "__main__":
    main()
