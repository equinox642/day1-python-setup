import pytest
from sqlalchemy import create_engine, func, select
from sqlalchemy.orm import sessionmaker

from database import Base
from models import Author, Book


@pytest.fixture
def test_session_factory():
    engine = create_engine("sqlite+pysqlite:///:memory:")
    Base.metadata.create_all(engine)
    factory = sessionmaker(bind=engine)
    yield factory
    engine.dispose()


def test_author_book_relationship_is_bidirectional(test_session_factory):
    with test_session_factory.begin() as session:
        author = Author(name="Ada Lovelace", books=[Book(title="Notes")])
        session.add(author)

    with test_session_factory() as session:
        author = session.scalar(select(Author).where(Author.name == "Ada Lovelace"))
        assert author is not None
        assert [book.title for book in author.books] == ["Notes"]
        assert author.books[0].author is author


def test_deleting_author_cascades_to_books(test_session_factory):
    with test_session_factory.begin() as session:
        session.add(Author(name="Grace Hopper", books=[Book(title="Compiler Design")]))

    with test_session_factory.begin() as session:
        author = session.scalar(select(Author).where(Author.name == "Grace Hopper"))
        session.delete(author)

    with test_session_factory() as session:
        assert session.scalar(select(func.count()).select_from(Book)) == 0


def test_demo_is_repeatable_and_prints_books(test_session_factory, monkeypatch, capsys):
    import demo

    monkeypatch.setattr(demo, "SessionLocal", test_session_factory)
    demo.main()
    demo.main()

    output = capsys.readouterr().out
    assert "Jane Austen's books:" in output
    assert "Pride and Prejudice" in output
    assert "Emma" in output
