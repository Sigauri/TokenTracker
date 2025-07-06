FROM python:3.12

WORKDIR /app

# Copy project files into container
COPY . /app

# Install dependencies
RUN pip install --no-cache-dir --upgrade -r requirements.txt

# Optional: expose debug port (only needed if using debug tools)
EXPOSE 5679

# Ensure Python can find poller/, bot/, common/
ENV PYTHONPATH=/app

# Start the poller script with debugpy
CMD ["python", "-m", "debugpy", "--listen", "0.0.0.0:5679", "-m", "poller.runner"]
