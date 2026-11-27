# News & HR Analytics API

REST API berbasis FastAPI yang melayani dua sumber data dalam satu layanan:

- **Artikel berita (ETL)**: artikel dari BBC, NYTimes, books.toscrape, dan quotes.toscrape di-scrape, dibersihkan dengan Pandas, lalu dimuat ke PostgreSQL.
- **HR Attrition (ELT)**: CSV IBM HR Attrition dimuat mentah ke PostgreSQL, lalu ditransformasi dengan SQL saat query.

Proyek ini adalah Mini Project 2 (Bootcamp AI Engineer, Session 11).

## Struktur

| File | Isi |
|---|---|
| `main.py` | Endpoint FastAPI, model Pydantic, dan autentikasi |
| `db.py` | Koneksi database dan semua fungsi query |
| `setup_data.py` | Skrip satu kali untuk membuat dan mengisi tabel |
| `.env` | Konfigurasi rahasia (tidak ikut di-push) |

## Menjalankan

```bash
pip install fastapi uvicorn sqlalchemy "psycopg[binary]" pandas pyjwt pydantic-settings requests beautifulsoup4
python setup_data.py
uvicorn main:app --reload
```

File `.env` harus berisi variabel berikut (nilainya jangan di-commit):

```
DATABASE_URL=
STUDENT_NAME=
INTERNAL_API_KEY=
JWT_SECRET=
CLIENT_ID=
CLIENT_SECRET=
```

`STUDENT_NAME` dipakai untuk nama tabel (`articles_<nama>` dan `raw_attrition_<nama>`), sebaiknya huruf kecil semua.

## Autentikasi

Semua endpoint di bawah (kecuali `/token`) bisa diakses dengan salah satu cara:

1. Header `X-API-Key: <INTERNAL_API_KEY>`
2. Header `Authorization: Bearer <access_token>`, token didapat dari `POST /token`

## Endpoint Mini Project 2

| Method | Path | Keterangan |
|---|---|---|
| GET | `/articles/search` | Cari artikel dengan filter `source`, `title`, `date_from`, `date_to`, dan pagination (`page`, `per_page`, maks 50) |
| GET | `/articles/stats` | Total artikel dan jumlah per source |
| GET | `/attrition/department/{dept_name}` | Statistik lengkap satu department, 404 jika tidak ditemukan |
| GET | `/attrition/risk-profile` | Karyawan high-risk: OverTime Yes, masa kerja < 3 tahun, gaji di bawah rata-rata department (`limit` default 20, maks 100) |
| POST | `/token` | Tukar `client_id` dan `client_secret` dengan JWT |

## Bukti Pengujian (Postman)

### 1. GET /articles/search tanpa filter (pagination default)

![articles search default - data](screenshots/01a-articles-search-data.png)

![articles search default - pagination](screenshots/01b-articles-search-pagination.png)

### 2. GET /articles/search dengan filter source + date_from

![articles search filter](screenshots/02-articles-search-filter.png)

### 3. GET /articles/search halaman 2

![articles search page 2](screenshots/03-articles-search-page2.png)

### 4. GET /articles/stats

![articles stats](screenshots/04-articles-stats.png)

### 5. GET /attrition/department/Sales

![department sales](screenshots/05-department-sales.png)

### 6. GET /attrition/risk-profile

![risk profile](screenshots/06-risk-profile.png)

### 7. POST /token

Nilai `client_secret` dan `access_token` disensor.

![post token](screenshots/07-post-token.png)
