FROM python:3.12
WORKDIR /app

COPY . /app
COPY requirements.txt .

RUN pip install --no-cache-dir --upgrade -r requirements.txt


EXPOSE 5678
COPY ./bot /app

CMD ["python", "-m", "debugpy", "--listen", "0.0.0.0:5678", "-m", "bot.bot"]
