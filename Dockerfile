# Dockerfile for a Hugging Face Docker Space
FROM python:3.11-slim

# Hugging Face runs containers as a normal user (id 1000); this avoids permission errors.
RUN useradd -m -u 1000 user
USER user
ENV PATH="/home/user/.local/bin:$PATH" \
    PYTHONUNBUFFERED=1
WORKDIR /home/user/app

# Install libraries first (Docker caches this step, so rebuilds are faster)
COPY --chown=user requirements.txt .
RUN pip install --no-cache-dir --user -r requirements.txt

# Copy the app, the brain, the model and the web page
COPY --chown=user main.py blynk_client.py robot_brain.py robot_command_model.joblib ./
COPY --chown=user web ./web

# Hugging Face expects port 7860
EXPOSE 7860
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "7860"]
