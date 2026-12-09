-- 1. Таблица главных карточек клиентов
CREATE TABLE IF NOT EXISTS customers (
    id SERIAL PRIMARY KEY,                  -- Уникальный ID клиента в нашей CRM
    name VARCHAR(100),                      -- Как зовут клиента
    phone VARCHAR(20) UNIQUE,               -- Телефон (главный идентификатор для склейки)
    status VARCHAR(50) DEFAULT 'new',       -- Общий статус
    created_at TIMESTAMP DEFAULT NOW()      -- Дата создания карточки
);

-- 2. Таблица профилей в соцсетях и мессенджерах (ОБЪЕДИНЕННАЯ, БЕЗ ДУБЛЕЙ)
CREATE TABLE IF NOT EXISTS social_profiles (
    id SERIAL PRIMARY KEY,
    customer_id INT REFERENCES customers(id) ON DELETE SET NULL, -- Ссылка на главную карточку
    platform VARCHAR(50) NOT NULL,          -- Название платформы: 'avito', 'telegram', 'vk', 'whatsapp'
    external_user_id VARCHAR(100) NOT NULL, -- ID пользователя внутри самой платформы
    username VARCHAR(100),                  -- Никнейм
    status VARCHAR(100) DEFAULT 'Уточнение ТЗ', -- Стадия воронки продаж (Битрикс-стиль)
    needs_manager BOOLEAN DEFAULT FALSE,     -- Флаг экстренного вызова человека нейросетью
    UNIQUE(platform, external_user_id)      -- Защита от дубликатов на одной платформе
);

-- 3. Таблица истории всех сообщений (Таймлайн)
CREATE TABLE IF NOT EXISTS messages (
    id SERIAL PRIMARY KEY,
    profile_id INT REFERENCES social_profiles(id) ON DELETE CASCADE, -- Из какого профиля пришло
    text TEXT NOT NULL,                     -- Текст сообщения
    is_incoming BOOLEAN NOT NULL,           -- TRUE если написал клиент, FALSE если ответили мы
    created_at TIMESTAMP DEFAULT NOW()      -- Точное время сообщения
);