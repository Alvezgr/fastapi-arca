from typing import Optional
from datetime import datetime
from sqlalchemy import Integer, String, DateTime, ForeignKey, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship
from fastapi_arca.database import Base


class AuthTicket(Base):
    __tablename__ = "arca_auth_tickets"

    id: Mapped[int] = mapped_column(primary_key=True)
    unique_id: Mapped[int] = mapped_column(Integer, unique=True, index=True)
    generated: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    expires: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    service: Mapped[str] = mapped_column(String(34))
    token: Mapped[str] = mapped_column(Text)
    signature: Mapped[str] = mapped_column(Text)

    owner_id: Mapped[int] = mapped_column(ForeignKey("arca_taxpayers.id"))
    owner: Mapped["TaxPayer"] = relationship("TaxPayer", back_populates="auth_tickets")

    def __repr__(self):
        return f"<AuthTicket(unique_id={self.unique_id}, service={self.service})>"
