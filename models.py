import datetime
from sqlalchemy.orm import Mapped, mapped_column, DeclarativeBase
from sqlalchemy import Date, BigInteger


class Base(DeclarativeBase):
    pass

class Expense(Base):
    __tablename__ = 'expenses'

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(BigInteger)
    summa: Mapped[int]
    description: Mapped[str]
    date: Mapped[datetime.date] = mapped_column(Date, nullable=False)