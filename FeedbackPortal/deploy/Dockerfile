# 双门户反馈系统 — 容器镜像（Python 3.11）
FROM python:3.11-slim

WORKDIR /srv

COPY requirements.txt pyproject.toml ./
COPY pkg ./pkg/
COPY configs ./configs/
COPY src ./src/
COPY app ./app/
COPY templates ./templates/
COPY static ./static/

RUN pip install --no-cache-dir -r requirements.txt \
    && pip install --no-cache-dir -e .

ENV FLASK_APP=app.main:app
ENV FLASK_DEBUG=0

EXPOSE 5010

CMD ["flask", "run", "--host=0.0.0.0", "--port=5010"]
