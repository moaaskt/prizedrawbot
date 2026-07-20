FROM python:3.12-slim

WORKDIR /app

ENV PYTHONUNBUFFERED=1

# Instala apenas as dependências do requirements (super leve)
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

CMD ["python", "bot_sorteio.py"]