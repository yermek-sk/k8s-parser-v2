# ЭТАП 1: Сборка (если бы у нас были библиотеки, требующие компиляции)
FROM python:3.11-slim AS builder

WORKDIR /app
COPY requirements.txt .
# Устанавливаем зависимости в папку 'install'
RUN pip install --user --no-cache-dir -r requirements.txt

# ЭТАП 2: Финальный (минимальный) образ
FROM python:3.11-slim

WORKDIR /app
# Копируем только установленные библиотеки из этапа 'builder'
COPY --from=builder /root/.local /root/.local
COPY . .

# Добавляем путь к библиотекам в переменные окружения
ENV PATH=/root/.local/bin:$PATH

RUN ls -R /root/.local/lib/python3.11/site-packages
CMD ["python", "-u", "src/main.py"]