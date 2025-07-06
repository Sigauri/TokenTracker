FROM python:3.12

WORKDIR /app

# Copy project files
COPY . /app

# Install dependencies
RUN pip install --no-cache-dir --upgrade -r requirements.txt

# Expose debug port if needed
EXPOSE 5678

# Set the Python path to /app so bot, poller, common are importable
ENV PYTHONPATH=/app

# Start bot
CMD ["python", "-m", "debugpy", "--listen", "0.0.0.0:5678", "-m", "bot.bot"]
