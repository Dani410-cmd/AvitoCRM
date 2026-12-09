import os
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession
from sqlalchemy.orm import DeclarativeBase

# 1. Задаем адрес нашей базы данных Postgres внутри сети Docker
# Обрати внимание: вместо localhost мы пишем имя контейнера 'postgres', Docker сам свяжет их
DATABASE_URL = "postgresql+asyncpg://crm_user:crm_password@postgres:5432/wood_crm_db"

# 2. Создаем движок (Engine) — это наш главный асинхронный насос для отправки запросов
engine = create_async_engine(DATABASE_URL, echo=True)

# 3. Создаем фабрику сессий — она будет штамповать новые подключения для каждого запроса
async_session = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False
)

# 4. Базовый класс для будущих ORM-моделей (таблиц)
class Base(DeclarativeBase):
    pass

# 5. Функция-помощник (зависимость), которая будет выдавать и закрывать сессии к БД
async def get_db():
    async with async_session() as session:
        yield session