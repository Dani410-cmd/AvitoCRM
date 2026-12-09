from pydantic import BaseModel, Field
from typing import List

class PostGenerationRequest(BaseModel):
    """Схема входящих данных (что мы отправляем ИИ-сервису)"""
    product_name: str = Field(..., description="Название мебели, например: 'Столик-подставка'")
    wood_type: str = Field(..., description="Порода дерева: 'Массив ясеня', 'Дуб' и т.д.")
    features: List[str] = Field(
        default=[], 
        description="Технические фичи (влагостойкость покрытия, выдерживаемый вес)"
    )
    use_cases: List[str] = Field(
        default=[], 
        description="Варианты применения (кофейный столик, тумба)"
    )

class PostGenerationResponse(BaseModel):
    """Схема строгого ответа от ИИ (то, что пойдет в соцсеть)"""
    title: str = Field(..., description="Заголовок формата: 'Название из массива [Породы] 🪵'")
    subtitle: str = Field(..., description="Короткая живая фраза на одну строку")
    advantages: List[str] = Field(
        ..., 
        description="Список из 2-3 сугубо практичных преимуществ (материал, влагозащита). Без воды!"
    )
    where_to_use: List[str] = Field(
        ..., 
        description="Список вариантов применения (2-3 пункта)"
    )
    cta: str = Field(..., description="Короткий призыв к действию: '📥 Узнать стоимость: пишите в сообщения!'")