FROM python:3.11-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY normalize.py engine.py faithfulness.py stt.py main.py demo.html ./
# LLM_API_KEY must be provided as an environment variable / platform secret. Never bake it into the image.
ENV PORT=8000
CMD ["sh", "-c", "uvicorn main:app --host 0.0.0.0 --port ${PORT}"]
