FROM python:3.14-alpine

COPY . /app

WORKDIR /app

RUN pip install --no-cache-dir -U .

RUN chown -R nobody: /app

USER nobody

WORKDIR /app/src

CMD ["python3", "main.py"]
