# FeedbackPortal_Lite — 极简单文件后端 + 模板静态资源
FROM python:3.11-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY app.py models.py config.py ./
COPY templates ./templates/
COPY static ./static/

ENV FLASK_APP=app:app
EXPOSE 5010

CMD ["flask", "--app", "app", "run", "--host=0.0.0.0", "--port=5010"]
