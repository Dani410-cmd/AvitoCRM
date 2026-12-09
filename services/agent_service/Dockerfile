# Используем образ Playwright, который уже гарантированно скачан на твой компьютер
FROM mcr.microsoft.com/playwright:v1.42.0-jammy

# Быстро разворачиваем пакетный менеджер pip и dev-зависимости Python из локального кэша Ubuntu
RUN apt-get update && apt-get install -y python3-pip python3-dev && ln -s /usr/bin/python3 /usr/bin/python

# Указываем рабочую папку микросервиса ИИ внутри контейнера
WORKDIR /app

# Копируем список зависимостей (FastAPI, google-generativeai, httpx и т.д.)
COPY requirements.txt ./

# Устанавливаем библиотеки Python через стабильное зеркало pypi во избежание сетевых таймаутов
RUN pip3 install --no-cache-dir -r requirements.txt --index-url https://pypi.tuna.tsinghua.edu.cn/simple

# Переносим весь остальной код агента (папки app, core, schemas) в контейнер
COPY . .

# Открываем порт, на котором будет слушать сервис ИИ-агента
EXPOSE 8001

# Команда для запуска FastAPI-сервера агента
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8001"]