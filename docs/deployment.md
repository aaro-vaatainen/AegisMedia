# Deployment

Development:

```powershell
copy .env.example .env
docker compose up --build
```

The compose file maps `127.0.0.1:8000` for local testing. For production-style internal deployments, remove host port mappings and let only upstream services on the Docker network call AegisMedia.

Set a real Fernet key in `AEGISMEDIA_MASTER_KEY`, rotate API keys through your secret manager, and mount persistent volumes for database and storage.
