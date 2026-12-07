FROM python:3.12-slim
RUN pip install --no-cache-dir boto3==1.35.99 && useradd -r -u 10001 panel
WORKDIR /app
COPY ironsquad_panel ./ironsquad_panel
USER 10001
ENV PANEL_BIND=127.0.0.1 PANEL_PORT=8080
CMD ["python", "-m", "ironsquad_panel.server"]
