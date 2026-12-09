from fastapi import FastAPI, HTTPException, Depends
from pydantic import BaseModel
from typing import List, Optional
import httpx

app = FastAPI(
    title="Wood CRM Messenger Service",
    description="Сервис приема сообщений от Авито-парсера, ВК, ТГ и отправки их в главный шлюз",
    version="1.1.0"
)

# Адрес нашего главного шлюза внутри сети Docker (порт 8000)
GATEWAY_URL = "http://gateway_service:8000"


# --- СХЕМЫ ДЛЯ ОДИНОЧНЫХ УВЕДОМЛЕНИЙ (ТГ / ВК / СТОРОННИЕ ВЕБХУКИ) ---
class IncomingWebhook(BaseModel):
    platform: str            # 'avito', 'telegram', 'vk'
    external_user_id: str    # ID пользователя внутри соцсети
    text: str                # Что именно написал клиент
    username: Optional[str] = None


# --- СХЕМЫ ДЛЯ ПАКЕТНОЙ СИНХРОНИЗАЦИИ ЧАТОВ АВИТО (ОТ PARSER.JS) ---
class SyncMessageItem(BaseModel):
    text: str
    direction: str

class ChatSyncPayload(BaseModel):
    chat_id: str
    username: str
    messages: List[SyncMessageItem]

class AvitoBulkSyncPayload(BaseModel):
    event_type: str
    payload: ChatSyncPayload


@app.post("/webhook/messages")
async def receive_message(webhook: IncomingWebhook):
    """
    Эндпоинт для одиночных входящих сообщений (например, интеграция с VK API или Telegram-ботом).
    """
    print(f"📥 Поймали одиночное сообщение из {webhook.platform}: {webhook.text}")
    
    async with httpx.AsyncClient() as client:
        try:
            payload = {
                "platform": webhook.platform,
                "external_user_id": webhook.external_user_id,
                "text": webhook.text,
                "is_incoming": True
            }
            # Пересылаем в стандартный обработчик сообщений бэкенда
            response = await client.post(f"{GATEWAY_URL}/customers/messages", json=payload)
            
            if response.status_code != 200:
                print(f"❌ Главный шлюз ответил ошибкой: {response.status_code}")
                
            return {"status": "processed"}
        except Exception as e:
            print(f"❌ Не удалось связаться с gateway_service: {e}")
            return {"status": "gateway_error", "details": str(e)}


@app.post("/webhooks/avito")
async def receive_avito_bulk_sync(data: AvitoBulkSyncPayload):
    """
    🔄 Эндпоинт-ретранслятор: принимает пакет истории чата от parser.js 
    и транслирует его напрямую в бэкенд gateway_service.
    """
    print(f"📦 [Ретранслятор] Приняли пакет чата от робота для клиента: {data.payload.username}")
    
    async with httpx.AsyncClient() as client:
        try:
            # Отправляем пакет без изменений в главный бэкенд, который защищен от дублей
            response = await client.post(
                f"{GATEWAY_URL}/webhooks/avito", 
                json=data.model_dump(),
                timeout=30.0
            )
            
            if response.status_code == 200:
                return response.json()
            else:
                print(f"❌ Бэкенд вернул ошибку при пакетной заливке: {response.status_code}")
                raise HTTPException(status_code=response.status_code, detail=response.text)
                
        except httpx.RequestError as e:
            print(f"❌ Ошибка сетевой ретрансляции пакета на бэкенд: {e}")
            # Возвращаем статус успеха роботу-парсеру, чтобы он не ломался, но логируем сбой у себя
            return {"status": "gateway_unreachable", "synced": 0}