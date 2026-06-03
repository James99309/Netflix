FROM python:3.11-slim
WORKDIR /svc
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . /svc/terminal_north
ENV PYTHONPATH=/svc
EXPOSE 18080
CMD ["uvicorn", "terminal_north.main:app", "--host", "0.0.0.0", "--port", "18080"]
