from datetime import datetime
from sqlalchemy import String, Integer, ForeignKey, Boolean, DateTime, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.database import Base

class Customer(Base):
    """Модель главной карточки клиента"""
    __tablename__ = "customers"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(100), nullable=True)
    phone: Mapped[str] = mapped_column(String(20), unique=True, nullable=True)
    status: Mapped[str] = mapped_column(String(50), default="new")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    # Связь с профилями в соцсетях (Один ко многим)
    # relationship говорит SQLAlchemy: «Автоматом подгружай все соцсети этого клиента»
    profiles: Mapped[list["SocialProfile"]] = relationship(back_populates="customer", cascade="all, delete-orphan")


class SocialProfile(Base):
    """Модель аккаунта в конкретной соцсети/мессенджере (Авито, ТГ, ВК)"""
    __tablename__ = "social_profiles"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    customer_id: Mapped[int] = mapped_column(Integer, ForeignKey("customers.id", ondelete="SET NULL"), nullable=True)
    platform: Mapped[str] = mapped_column(String(30), nullable=False)  # 'avito', 'telegram', 'vk'
    external_user_id: Mapped[str] = mapped_column(String(100), nullable=False) # ID из API платформы
    username: Mapped[str] = mapped_column(String(100), nullable=True)

    # Обратные связи для удобной навигации в коде
    customer: Mapped["Customer"] = relationship(back_populates="profiles")
    messages: Mapped[list["Message"]] = relationship(back_populates="profile", cascade="all, delete")


class Message(Base):
    """Модель истории сообщений для таймлайна"""
    __tablename__ = "messages"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    profile_id: Mapped[int] = mapped_column(Integer, ForeignKey("social_profiles.id", ondelete="CASCADE"), nullable=False)
    text: Mapped[str] = mapped_column(Text, nullable=False)
    is_incoming: Mapped[bool] = mapped_column(Boolean, nullable=False)  # True - от клиента, False - наш ответ
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    profile: Mapped["SocialProfile"] = relationship(back_populates="messages")