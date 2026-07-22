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

## Catalog Tools Manual Smoke Test

Bu bölüm catalog tools'larını terminalden manuel çalıştırmayı açıklar. Testler, gerçek PostgreSQL veritabanını kullanır ancak veri oluşturmaz veya değiştirmez.

### Ön Koşullar

- Docker servisleri çalışıyor (`docker compose up -d`)
- PostgreSQL hazır ve erişilebilir
- Alembic migration'ları uygulanmış (`uv run alembic upgrade head`)
- Proje kök dizininde bulunuluyor

### PowerShell Hazırlığı

```powershell
$env:PYTHONPATH = (Resolve-Path "backend/src").Path
```

### Komutlar

#### Catalog Listeleme

```powershell
uv run python -m app.scripts.catalog_tools list
```

#### Ürün Arama

```powershell
uv run python -m app.scripts.catalog_tools search "Siemens"
uv run python -m app.scripts.catalog_tools search "Siemens" --manufacturer "Siemens" --limit 5
uv run python -m app.scripts.catalog_tools search "Inactive" --include-inactive
```

#### Ürün Detayı

```powershell
uv run python -m app.scripts.catalog_tools get GERCEK_PRODUCT_UUID
```

`GERCEK_PRODUCT_UUID` değerini, arama komutunun çıktısından alabilirsiniz.

### Script Özellikleri

- Gerçek PostgreSQL veritabanını kullanır
- Veri oluşturmaz veya değiştirmez
- Sonuçları ToolResult JSON sözleşmesiyle yazdırır
- Başarısız sonuçlarda exit code 1 döndürür

## Technical Request Analysis Smoke Test (OpenAI)

Bu bölüm, teknik talep analiz script'ini gerçek OpenAI structured-output çağrısı ile manuel doğrulamak için kullanılır.

### Güvenlik ve Ön Koşullar

- OpenAI API key gereklidir.
- `.env` dosyası Git'e commit edilmemelidir.
- API key terminal çıktısında, ekran görüntülerinde veya dokümantasyonda paylaşılmamalıdır.
- Gerçek API çağrısı kullanım maliyeti oluşturabilir.
- Varsayılan model `gpt-5.6-terra` değeridir ve `OPENAI_MODEL` ile değiştirilebilir.
- Script database veya PostgreSQL bağlantısı gerektirmez.
- Başarılı çağrı exit code `0`, kontrollü hata exit code `1`, argparse kullanım hatası exit code `2` döner.

### `.env` Hazırlığı

- Mevcut `.env` dosyanız yoksa `.env.example` dosyasını `.env` olarak kopyalayabilirsiniz.
- `LLM_PROVIDER=openai` olarak ayarlayın.
- Mevcut `.env` dosyası varsa üzerine yazmayın; yalnızca gerekli `OPENAI_*` alanlarını dikkatli şekilde güncelleyin.
- `OPENAI_API_KEY` satırına gerçek anahtarı yalnızca kendi yerel ortamınızda girin.

### PowerShell Hazırlığı

```powershell
$env:PYTHONPATH = (Resolve-Path "backend/src").Path
```

### Metinle Çalıştırma

```powershell
uv run python -m app.scripts.analyze_technical_request `
  --text "5 adet Siemens S7-1200 PLC ve 10 adet 24V DC güç kaynağı gerekiyor."

$LASTEXITCODE
```

### Dosyadan Çalıştırma

```powershell
uv run python -m app.scripts.analyze_technical_request `
  --file request.txt

$LASTEXITCODE
```

## Local Ollama LangGraph Smoke Test

Bu bölüm, teknik talep analiz script'ini yerel Ollama ve gerçek LangGraph akışı ile manuel doğrulamak için kullanılır.

### Güvenlik ve Ön Koşullar

- Ollama yerel olarak kurulu ve çalışıyor olmalıdır.
- Bu akış OpenAI API key gerektirmez.
- Yerel çalışmada API kullanım ücreti oluşmaz.
- Model bilgisayar kaynaklarını kullanır.
- İlk model yüklemesi sonraki çağrılardan daha yavaş olabilir.
- Varsayılan model `llama3.1:8b`.
- `ollama list` ile yüklü modeller görülebilir.
- Script database veya PostgreSQL bağlantısı gerektirmez.
- Ancak shared Settings nedeniyle mevcut `DATABASE_URL` config değeri yine bulunmalıdır.
- API key veya talep metni hata JSON'ına yazılmaz.
- Script gerçek compiled LangGraph'ı `ainvoke()` ile çalıştırır.
- Success final state status `completed` ve exit code `0`.
- Controlled failure status `failed` ve exit code `1`.

### `.env` Hazırlığı

- Mevcut `.env` dosyanız yoksa `.env.example` dosyasını `.env` olarak kopyalayabilirsiniz.
- Varsayılan ayarlar `LLM_PROVIDER=ollama` olarak gelir.
- Gerekirse `OLLAMA_HOST`, `OLLAMA_MODEL`, `OLLAMA_TIMEOUT_SECONDS` ayarlarını güncelleyin.

### PowerShell Hazırlığı

```powershell
$env:PYTHONPATH = (Resolve-Path "backend/src").Path

ollama list
```

### Metinle Çalıştırma

```powershell
uv run python -m app.scripts.analyze_technical_request `
  --text "5 adet Siemens S7-1200 PLC ve 10 adet 24V DC güç kaynağı gerekiyor."

$LASTEXITCODE
```

### Dosyadan Çalıştırma

```powershell
uv run python -m app.scripts.analyze_technical_request `
  --file request.txt

$LASTEXITCODE
```

### Doğrulama Komutları

```powershell
uv run pytest -q
uv run ruff check backend
uv run ruff format --check backend
```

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
