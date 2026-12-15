FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY app.py imaging.py engine.py ./
COPY 001.sql Workspace.html ./
CMD ["python","-m","uvicorn","app:app","--host","0.0.0.0","--port","8000"]
