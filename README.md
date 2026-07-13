# B2B Sales Agent

AI destekli B2B teknik satış operasyon platformu.

## İlk MVP

- Gelen teknik talepleri analiz etme
- PDF ve ürün kataloglarında arama
- Ürün ve alternatif ürün önerme
- Teklif taslağı hazırlama
- İnsan onayı süreci

## Local Development

### Infrastructure

```powershell
docker compose up -d
```

### Backend

```powershell
uv run uvicorn app.main:app --app-dir backend/src --host 127.0.0.1 --port 8000 --reload
```

Backend API:

* [http://127.0.0.1:8000](http://127.0.0.1:8000)
* [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs)

### Frontend

```powershell
cd frontend
npm run dev
```

Frontend:

* [http://localhost:3000](http://localhost:3000)

### Tests

```powershell
uv run pytest
uv run ruff check backend
```

## Backend Health Checks

### Liveness

```text
GET /api/v1/health/live
```

FastAPI uygulamasının çalıştığını kontrol eder.

### Readiness

```text
GET /api/v1/health/ready
```

PostgreSQL gibi zorunlu altyapı bağımlılıklarının kullanılabilir olduğunu kontrol eder.

### Request headers

Her API cevabı aşağıdaki header'ları içerir:

* `X-Request-ID`
* `X-Process-Time-Ms`

## Database Migrations

Create a migration:

```powershell
uv run alembic revision --autogenerate -m "migration description"
```

Apply migrations:

```powershell
uv run alembic upgrade head
```

Show current revision:

```powershell
uv run alembic current
```

Rollback one migration:

```powershell
uv run alembic downgrade -1
```

Application tables must be created and modified through Alembic migrations.
Do not use Base.metadata.create_all() in application startup.
