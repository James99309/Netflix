# Stage 1: Build Vue frontend
FROM node:20-slim AS frontend
WORKDIR /build
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci
COPY frontend/ .
RUN npm run build

# Stage 2: Python backend + built frontend
FROM python:3.11-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -i https://pypi.tuna.tsinghua.edu.cn/simple --trusted-host pypi.tuna.tsinghua.edu.cn -r requirements.txt
COPY . .
COPY --from=frontend /build/dist ./frontend/dist
RUN mkdir -p uploads/floor_plans
EXPOSE 5001
# S8: gunicorn gthread (1 worker × 16 threads) — 同进程多线程绕开 Werkzeug 单连接限制,
#   保留 SSE Hub 内存共享 (多 worker 会让事件跨进程丢, sse_hub.py 注释里明确). 单进程 16 线程对当前规模够用.
#   --timeout 120: SSE long poll 期间 worker 不会被误判 timeout.
#   --access/--error logfile -: stdout 收日志.
CMD ["gunicorn", "--workers", "1", "--threads", "16", "--worker-class", "gthread", "--timeout", "120", "--bind", "0.0.0.0:5001", "--access-logfile", "-", "--error-logfile", "-", "run:app"]
