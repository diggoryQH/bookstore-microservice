FROM python:3.11-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
RUN python manage.py migrate --run-syncdb
ENV DJANGO_RUN_NEO4J_INIT=true
CMD ["python", "manage.py", "runserver", "0.0.0.0:8000"]
