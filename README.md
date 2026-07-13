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
