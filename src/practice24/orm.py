"""Декларативное отображение рисунка 24 на таблицы SQLite."""

from sqlalchemy import ForeignKey
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    """Базовый класс SQLAlchemy."""


class Entity(Base):
    """Посетитель и информация о его окружении."""

    __tablename__ = "entity"

    identifier: Mapped[int] = mapped_column(primary_key=True)
    created: Mapped[int | None]
    ip: Mapped[str | None]
    locale: Mapped[str | None]
    platform: Mapped[str | None]


class Assignment(Base):
    """Вычислительная задача посетителя."""

    __tablename__ = "assignment"

    identifier: Mapped[int] = mapped_column(primary_key=True)
    created: Mapped[int | None]
    parameter: Mapped[str | None]
    entity: Mapped[int] = mapped_column(
        ForeignKey("entity.identifier", ondelete="RESTRICT"), index=True,
    )
    tags: Mapped[str | None]
    stage: Mapped[str | None]
    triggered: Mapped[int | None]


class Feedback(Base):
    """Результат выполнения задачи."""

    __tablename__ = "feedback"

    identifier: Mapped[int] = mapped_column(primary_key=True)
    created: Mapped[int | None]
    output: Mapped[str | None]
    stage: Mapped[str | None]
    exception: Mapped[str | None]
    assignment: Mapped[int] = mapped_column(
        ForeignKey("assignment.identifier", ondelete="CASCADE"), index=True,
    )
    cache_hit: Mapped[int | None]
    duration: Mapped[int | None]
