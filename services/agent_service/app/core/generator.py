import os
from google import genai
from google.genai import types
from app.schemas.post_schema import PostGenerationRequest, PostGenerationResponse

# 1. Инициализация клиента. Токен API автоматически подтянется из переменной окружения GEMINI_API_KEY
client = genai.Client()

# 2. Жесткая системная инструкция (Tone of Voice)
SYSTEM_INSTRUCTION = """
Ты — профессиональный копирайтер для компании по производству мебели из массива дерева.
Твоя задача — писать ультракороткие, емкие и практичные посты для Авито и соцсетей.

СТРОГИЕ ПРАВИЛА:
1. НИКАКОЙ ВОДЫ. Никаких лирических вступлений и фраз вроде "тепло домашнего очага", "уникальный шедевр", "кочует по квартире".
2. Максимальная практичность. Пиши только факты о надежности, 100% массиве дерева, влагозащитном покрытии и простом уходе.
3. Стиль должен быть человечным, но коротким. Текст должен сканироваться глазами за 3 секунды.
4. Выдавай ответ СТРОГО в формате JSON, соответствующем заданной схеме. Не добавляй никаких приветствий или комментариев от себя.
"""

def generate_furniture_post(data: PostGenerationRequest) -> PostGenerationResponse:
    """
    Функция принимает параметры мебели, собирает промпт, 
    вызывает Gemini API и возвращает строго структурированный JSON.
    """
    
    # 3. Собираем понятный для ИИ промпт из входящих данных
    user_prompt = f"Сгенерируй пост для следующего изделия:\n"
    user_prompt += f"- Наименование: {data.product_name}\n"
    user_prompt += f"- Порода дерева: {data.wood_type}\n"
    
    if data.features:
        user_prompt += f"- Технические особенности: {', '.join(data.features)}\n"
    if data.use_cases:
        user_prompt += f"- Варианты применения: {', '.join(data.use_cases)}\n"

    # 4. Делаем запрос к модели
    response = client.models.generate_content(
        model='gemini-2.5-flash',  # Наша быстрая и дешевая рабочая лошадка
        contents=user_prompt,
        config=types.GenerateContentConfig(
            system_instruction=SYSTEM_INSTRUCTION,
            temperature=0.1,  # Минимальная «фантазия», чтобы ИИ не выдумывал воду
            response_mime_type="application/json",  # Требуем JSON на выходе
            response_schema=PostGenerationResponse, # Передаем нашу Pydantic-модель как трафарет!
        ),
    )
    
    # 5. Превращаем строку JSON от ИИ в готовый Python-объект, прогоняя через валидацию
    return PostGenerationResponse.model_validate_json(response.text)