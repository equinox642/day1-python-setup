"""Create and display a sample author and their books."""

from sqlalchemy import select

from database import SessionLocal
from models import Author, Book


def main() -> None:
    with SessionLocal.begin() as session:
        author = session.scalar(select(Author).where(Author.name == "Jane Austen"))
        if author is None:
            author = Author(
                name="Jane Austen",
                books=[Book(title="Pride and Prejudice"), Book(title="Emma")],
            )
            session.add(author)

    with SessionLocal() as session:
        author = session.scalar(select(Author).where(Author.name == "Jane Austen"))
        if author is not None:
            print(f"{author.name}'s books:")
            for book in author.books:
                print(f"- {book.title}")


if __name__ == "__main__":
    main()
