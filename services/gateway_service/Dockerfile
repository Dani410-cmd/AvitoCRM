# Вместо неработающего Python-образа берем тот, который точно есть локально
FROM mcr.microsoft.com/playwright:v1.42.0-jammy

# Доустанавливаем python-pip (он возьмется из локальных пакетов образа)
RUN apt-get update && apt-get install -y python3-pip python3-dev && ln -s /usr/bin/python3 /usr/bin/python

WORKDIR /app

COPY requirements.txt ./
# Используем зеркало для pip на случай локальных сетевых затыков
RUN pip3 install --no-cache-dir -r requirements.txt --index-url https://pypi.tuna.tsinghua.edu.cn/simple

COPY . .

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]