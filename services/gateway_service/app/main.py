import logging
from fastapi import FastAPI, HTTPException, Depends, Query, status
from pydantic import BaseModel
from sqlalchemy import Column, Integer, String, Boolean, DateTime, ForeignKey
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from sqlalchemy.orm import sessionmaker, declarative_base
from sqlalchemy.future import select
from typing import List, Optional
from datetime import datetime, timezone
import httpx
import os

# --- 0. НАСТРОЙКА ЛОГИРОВАНИЯ ---
logging.basicConfig(level=logging.INFO, format='%(asctime)s [%(levelname)s] %(message)s')
logger = logging.getLogger("crm_gateway")

# --- 1. НАСТРОЙКА БАЗЫ ДАННЫХ ---
DATABASE_URL = os.getenv("DATABASE_URL", "postgresql+asyncpg://crm_user:crm_password@postgres:5432/wood_crm_db")

# echo=False убирает SQL-шум в логах
engine = create_async_engine(DATABASE_URL, echo=False)
AsyncSessionLocal = sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
Base = declarative_base()

async def get_db():
    async with AsyncSessionLocal() as session:
        try:
            yield session
        finally:
            await session.close()

# --- 2. SQLALCHEMY МОДЕЛИ ---
class Customer(Base):
    __tablename__ = 'customers'
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String)
    phone = Column(String, unique=True, nullable=True)

class SocialProfile(Base):
    __tablename__ = 'social_profiles'
    id = Column(Integer, primary_key=True, index=True)
    customer_id = Column(Integer, ForeignKey('customers.id'))
    platform = Column(String)
    external_user_id = Column(String, unique=True)
    username = Column(String)
    status = Column(String, default="Уточнение ТЗ")
    needs_manager = Column(Boolean, default=False)

class Message(Base):
    __tablename__ = 'messages'
    id = Column(Integer, primary_key=True, index=True)
    profile_id = Column(Integer, ForeignKey('social_profiles.id'))
    text = Column(String)
    is_incoming = Column(Boolean)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc).replace(tzinfo=None))

# --- 3. ИНИЦИАЛИЗАЦИЯ FASTAPI ---
app = FastAPI(title="Wood CRM API Gateway")

# --- 4. СХЕМЫ ---
class CustomerCreate(BaseModel):
    name: str
    phone: str

class PostGenerateInput(BaseModel):
    product_name: str
    wood_type: str
    platform: str 
    features: List[str] = []

class AvitoBulkSyncPayload(BaseModel):
    event_type: str
    payload: dict

# --- 5. ЭНДПОИНТЫ ---

@app.post("/webhooks/avito")
async def avito_webhook(data: AvitoBulkSyncPayload, db: AsyncSession = Depends(get_db)):
    payload = data.payload
    chat_id = str(payload.get("chat_id", ""))
    username = payload.get("username", "Авито Клиент")
    incoming_messages = payload.get("messages", [])

    if not chat_id:
        raise HTTPException(status_code=400, detail="Missing chat_id")

    logger.info(f"🔄 [Sync] Обработка чата: {chat_id} (Пользователь: {username})")

    # 1. Поиск профиля
    res_p = await db.execute(select(SocialProfile).where(SocialProfile.external_user_id == chat_id))
    profile = res_p.scalar_one_or_none()

    if not profile:
        new_customer = Customer(name=username, phone=None)
        db.add(new_customer)
        await db.flush()

        profile = SocialProfile(
            customer_id=new_customer.id, platform="avito",
            external_user_id=chat_id, username=username, status="Уточнение ТЗ"
        )
        db.add(profile)
        await db.flush()

    # 2. Фильтрация дублей
    res_m = await db.execute(select(Message.text).where(Message.profile_id == profile.id))
    existing_texts = set(res_m.scalars().all())

    added_count = 0
    for msg in incoming_messages:
        text_content = msg.get("text", "").strip()
        if text_content and text_content not in existing_texts:
            new_msg = Message(
                profile_id=profile.id,
                text=text_content,
                is_incoming=(msg.get("direction") == "incoming")
            )
            db.add(new_msg)
            existing_texts.add(text_content)
            added_count += 1

    if added_count > 0:
        await db.commit()
        logger.info(f"✅ [Sync] Успешно добавлено {added_count} новых сообщений для {chat_id}")
    else:
        logger.info(f"⏭️ [Sync] Новых сообщений нет для {chat_id}")

    return {"status": "success", "synced": added_count}

@app.post("/customers")
async def create_customer(data: CustomerCreate, db: AsyncSession = Depends(get_db)):
    query = select(Customer).where(Customer.phone == data.phone)
    result = await db.execute(query)
    existing_customer = result.scalar_one_or_none()
    
    if existing_customer:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Клиент с таким телефоном уже существует в CRM")
        
    new_customer = Customer(name=data.name, phone=data.phone)
    db.add(new_customer)
    await db.commit() 
    await db.refresh(new_customer)
    return {"status": "success", "customer_id": new_customer.id}

@app.get("/customers/list")
async def list_customers(
    platforms: Optional[List[str]] = Query(None), 
    statuses: Optional[List[str]] = Query(None), 
    needs_manager: Optional[str] = None, 
    db: AsyncSession = Depends(get_db)
):
    query = select(SocialProfile)
    
    if platforms and "Все" not in platforms:
        lower_platforms = [p.lower() for p in platforms]
        query = query.where(SocialProfile.platform.in_(lower_platforms))
    
    result = await db.execute(query)
    profiles = result.scalars().all()
    
    output = []
    for p in profiles:
        current_status = getattr(p, "status", "Уточнение ТЗ") or "Уточнение ТЗ"
            
        if statuses and "Все" not in statuses and current_status not in statuses:
            continue
            
        client_needs_manager = getattr(p, "needs_manager", False)
        
        if needs_manager == "Только вызов менеджера 🚨" and not client_needs_manager:
            continue
        if needs_manager == "Только ИИ (Автоматические) 🤖" and client_needs_manager:
            continue
            
        output.append({
            "customer_id": p.customer_id,
            "username": p.username,
            "platform": p.platform.upper(),
            "external_user_id": p.external_user_id,
            "status": current_status,
            "needs_manager": client_needs_manager
        })
    return {"customers": output}

@app.post("/customers/{customer_id}/update-status")
async def update_customer_status(customer_id: int, status_str: str = Query(..., alias="status"), db: AsyncSession = Depends(get_db)):
    query = select(SocialProfile).where(SocialProfile.customer_id == customer_id)
    result = await db.execute(query)
    profile = result.scalar_one_or_none()
    
    if profile:
        profile.status = status_str
        db.add(profile)
        await db.commit()
        return {"status": "success", "new_status": status_str}
    raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Профиль не найден")

@app.post("/customers/{customer_id}/update-platform")
async def update_customer_platform(customer_id: int, platform: str, db: AsyncSession = Depends(get_db)):
    query = select(SocialProfile).where(SocialProfile.customer_id == customer_id)
    result = await db.execute(query)
    profile = result.scalar_one_or_none()
    
    if profile:
        profile.platform = platform.lower()
        db.add(profile)
        await db.commit()
        return {"status": "success", "new_platform": platform}
    raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Профиль не найден")

@app.get("/customers/{customer_id}/timeline")
async def get_customer_timeline(customer_id: int, db: AsyncSession = Depends(get_db)):
    query = (
        select(Message)
        .join(SocialProfile)
        .where(SocialProfile.customer_id == customer_id)
        .order_by(Message.created_at.asc())
    )
    result = await db.execute(query)
    messages = result.scalars().all()
    
    timeline = []
    for m in messages:
        timeline.append({
            "text": m.text,
            "is_incoming": m.is_incoming,
            "time": m.created_at.isoformat()
        })
    return {"customer_id": customer_id, "timeline": timeline}

@app.post("/customers/{customer_id}/suggest-reply")
async def suggest_reply(customer_id: int, db: AsyncSession = Depends(get_db)):
    query = (
        select(Message)
        .join(SocialProfile)
        .where(SocialProfile.customer_id == customer_id)
        .order_by(Message.created_at.asc())
    )
    result = await db.execute(query)
    messages = result.scalars().all()
    
    if not messages:
        return {"reply_text": "История переписки пуста. Не на что отвечать!", "needs_manager": False}

    history_payload = [{"text": m.text, "is_incoming": m.is_incoming} for m in messages]
    AGENT_REPLY_URL = "http://agent_service:8001/api/v1/reply"
    
    async with httpx.AsyncClient() as client:
        try:
            response = await client.post(AGENT_REPLY_URL, json={"history": history_payload}, timeout=60.0)
            
            if response.status_code != 200:
                raise HTTPException(
                    status_code=status.HTTP_502_BAD_GATEWAY, 
                    detail=f"ИИ-сервис вернул ошибку: {response.text}"
                )
            
            data = response.json()
            
            query_p = select(SocialProfile).where(SocialProfile.customer_id == customer_id)
            res_p = await db.execute(query_p)
            profile = res_p.scalar_one_or_none()
            
            if profile:
                profile.needs_manager = data.get("needs_manager", False)
                db.add(profile)
                await db.commit()
                
            return data

        except httpx.RequestError as exc:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE, 
                detail=f"Ошибка связи с ИИ-агентом: {str(exc)}"
            )

@app.post("/customers/generate-post")
async def gateway_generate_post(data: PostGenerateInput):
    AGENT_GENERATE_URL = "http://agent_service:8001/api/v1/generate"
    async with httpx.AsyncClient() as client:
        try:
            payload = {
                "product_name": data.product_name,
                "wood_type": data.wood_type,
                "platform": data.platform,
                "features": data.features
            }
            response = await client.post(AGENT_GENERATE_URL, json=payload, timeout=60.0)
            if response.status_code == 200:
                return response.json()
            raise HTTPException(status_code=response.status_code, detail=response.text)
        except httpx.RequestError as exc:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE, 
                detail=f"Ошибка генератора постов через шлюз: {str(exc)}"
            )