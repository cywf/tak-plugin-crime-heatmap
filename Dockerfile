FROM python:3.11-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY src/ ./src/
RUN mkdir -p /app/data /app/logs && \
    useradd -m -u 1000 crimeuser && \
    chown -R crimeuser:crimeuser /app
USER crimeuser
CMD ["python", "-u", "src/crime_heatmap.py"]
