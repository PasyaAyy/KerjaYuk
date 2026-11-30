# Arsitektur dan Rancangan Sistem KerjaYuk

Dokumen ini menjelaskan arsitektur sistem KerjaYuk berdasarkan implementasi backend, database, frontend, container, dan pipeline CI/CD yang tersedia pada repository.

## 1. Stack dan Teknologi

Teknologi yang digunakan dalam proyek KerjaYuk:

- **FastAPI + Python 3.12** sebagai framework REST API.
- **PostgreSQL 16** sebagai database relasional.
- **SQLAlchemy** sebagai ORM untuk mengelola interaksi database.
- **Alembic** untuk mengelola migrasi database.
- **Nginx** sebagai web server frontend sekaligus reverse proxy API.
- **Docker dan Docker Compose** untuk menjalankan aplikasi dalam container.
- **Jenkins** untuk menjalankan pipeline CI/CD.
- **Pytest dan Ruff** untuk pengujian dan pemeriksaan kualitas kode.

## 2. Arsitektur Sistem

Sistem KerjaYuk terdiri dari frontend, Nginx, backend API, database PostgreSQL, penyimpanan CV, dan Jenkins.

Alur komunikasi sistem:

1. Pengguna mengakses aplikasi melalui browser pada port host 8000.
2. Nginx menyajikan file frontend dari direktori `/usr/share/nginx/html`.
3. Request ke endpoint `/api/` diteruskan ke FastAPI pada port 8000 di dalam jaringan Docker.
4. FastAPI memproses request dan berkomunikasi dengan PostgreSQL.
5. File CV disimpan pada volume `cv_data_volume`.
6. Jenkins menjalankan proses pengujian, build image, dan deployment sesuai konfigurasi pipeline.

### Diagram Arsitektur

```mermaid
flowchart LR
    User[Pengguna / Browser]
    Nginx[Nginx<br/>Frontend dan Reverse Proxy]
    API[FastAPI<br/>Python 3.12]
    DB[(PostgreSQL 16)]
    CV[(cv_data_volume)]
    Jenkins[Jenkins CI/CD]
    GitHub[GitHub]

    User -->|HTTP :8000| Nginx
    Nginx -->|File HTML CSS JS| User
    Nginx -->|/api dan /health| API
    API -->|SQLAlchemy| DB
    API -->|Baca dan tulis CV| CV
    GitHub -->|Push / Webhook| Jenkins
    Jenkins -->|Build dan Deploy| API
    Jenkins -->|Build dan Deploy| Nginx
```

## 3. Model Data Database

Database KerjaYuk menggunakan empat entitas utama:

- Companies
- Jobs
- Applicants
- Applications

### Entity Relationship Diagram (ERD)

```mermaid
erDiagram
    COMPANIES ||--o{ JOBS : publishes
    JOBS ||--o{ APPLICATIONS : receives
    APPLICANTS ||--o{ APPLICATIONS : submits

    COMPANIES {
        int id PK
        varchar name
        text description
        varchar location
        varchar website
        datetime created_at
    }

    JOBS {
        int id PK
        int company_id FK
        varchar title
        text description
        varchar location
        varchar employment_type
        date expires_at
        datetime created_at
    }

    APPLICANTS {
        int id PK
        varchar name
        varchar email UK
        datetime created_at
    }

    APPLICATIONS {
        int id PK
        int job_id FK
        int applicant_id FK
        varchar cv_path
        varchar status
        datetime applied_at
    }
```

### Penjelasan Entitas

**1. Companies**

Menyimpan informasi perusahaan yang menyediakan lowongan pekerjaan.

- `id`: identitas unik perusahaan.
- `name`: nama perusahaan, wajib diisi maksimal 200 karakter.
- `description`: deskripsi perusahaan.
- `location`: lokasi perusahaan, maksimal 200 karakter.
- `website`: alamat website perusahaan.
- `created_at`: waktu pembuatan data.

**2. Jobs**

Menyimpan informasi lowongan pekerjaan yang diterbitkan perusahaan.

- `id`: identitas unik lowongan.
- `company_id`: foreign key yang mengacu pada Companies.
- `title`: judul lowongan, maksimal 200 karakter.
- `description`: deskripsi lowongan.
- `location`: lokasi pekerjaan, maksimal 200 karakter.
- `employment_type`: jenis pekerjaan.
- `expires_at`: tanggal berakhirnya lowongan.
- `created_at`: waktu pembuatan lowongan.

**3. Applicants**

Menyimpan informasi pelamar yang menggunakan platform KerjaYuk.

- `id`: identitas unik pelamar.
- `name`: nama pelamar.
- `email`: alamat email pelamar yang bersifat unik.
- `created_at`: waktu pembuatan data pelamar.

**4. Applications**

Menyimpan informasi pengajuan lamaran pekerjaan.

- `id`: identitas unik lamaran.
- `job_id`: foreign key yang mengacu pada Jobs.
- `applicant_id`: foreign key yang mengacu pada Applicants.
- `cv_path`: lokasi penyimpanan file CV.
- `status`: status proses lamaran.
- `applied_at`: waktu pengajuan lamaran.

### Ketentuan Database

- Email pelamar harus unik.
- Kombinasi `job_id` dan `applicant_id` memiliki unique constraint untuk mencegah lamaran ganda pada lowongan yang sama.
- Penghapusan perusahaan dapat menghapus lowongan terkait melalui cascade.
- Penghapusan lowongan dapat menghapus lamaran terkait melalui cascade.
- Jenis pekerjaan dibatasi menjadi `MAGANG`, `PARUH_WAKTU`, dan `PENUH_WAKTU`.
- Status lamaran terdiri dari `DIKIRIM`, `DITINJAU`, `DITERIMA`, dan `DITOLAK`.
- Database menggunakan PostgreSQL dengan SQLAlchemy dan migrasi Alembic.

## 4. Validasi Data

Validasi dilakukan menggunakan Pydantic sebelum data diproses oleh backend.

Ketentuan validasi utama:

| Data | Aturan |
|---|---|
| Nama perusahaan | Wajib, 1–200 karakter |
| Lokasi perusahaan | Opsional, maksimal 200 karakter |
| Website | Opsional, harus berupa URL valid |
| Judul lowongan | Wajib, 1–200 karakter |
| Deskripsi lowongan | Wajib, minimal 1 karakter |
| Lokasi pekerjaan | Wajib, 1–200 karakter |
| Jenis pekerjaan | Menggunakan enum yang telah ditentukan |
| Status lamaran | Menggunakan enum yang telah ditentukan |

## 5. Container dan Deployment

Docker Compose mengelola service aplikasi berikut:

| Service | Fungsi |
|---|---|
| `api` | Menjalankan backend FastAPI |
| `db` | Menjalankan PostgreSQL 16 |
| `nginx` | Menyajikan frontend dan meneruskan request API |
| `jenkins` | Menjalankan Jenkins menggunakan profile `ci` |

Port yang digunakan:

- Nginx: host `8000` menuju container `80`.
- Jenkins: host `8080` menuju container `8080`, dengan binding localhost.

Volume yang digunakan:

- `postgres_data`: menyimpan data PostgreSQL.
- `cv_data_volume`: menyimpan file CV.
- `jenkins_home`: menyimpan data Jenkins.

API menggunakan image Python 3.12-slim dengan multi-stage build. Container API dijalankan menggunakan user non-root `appuser`.

Nginx menggunakan image `nginx:1.30-alpine` dan menyajikan file frontend dari folder `web/`.

## 6. Pipeline CI/CD

Pipeline CI/CD didefinisikan dalam `Jenkinsfile` dan dipicu oleh GitHub Push.

Tahapan pipeline:

1. **Checkout:** mengambil source code dan menentukan identitas build.
2. **Test:** memasang dependency, menjalankan Ruff, pytest, dan membangun laporan.
3. **Build Image:** membangun image Docker untuk API dan Nginx.
4. **Push Image:** mengirim image ke Docker Hub khusus untuk release dari branch `main`.
5. **Deploy:** menarik image dan menjalankan service database, API, serta Nginx menggunakan Docker Compose.
6. **Smoke Test:** memeriksa endpoint `/health` untuk memastikan aplikasi merespons dengan HTTP 200.

Pipeline membedakan build biasa dengan release utama. Proses push image dan deployment hanya dilakukan ketika pipeline berjalan untuk job `KerjaYuk-Deploy` dan checkout berasal dari `origin/main`.

## 7. Aturan Proses Lamaran

Alur perubahan status lamaran:

```text
DIKIRIM -> DITINJAU -> DITERIMA
                     -> DITOLAK
```

Status digunakan untuk menggambarkan tahapan proses seleksi pelamar.

## 8. Pengembangan Selanjutnya

Pengembangan lanjutan dapat mencakup:

1. Penambahan autentikasi dan otorisasi pengguna.
2. Pengembangan pagination dan filter lowongan.
3. Penyempurnaan dashboard perusahaan dan pelamar.
4. Pengembangan monitoring pipeline CI/CD.
5. Penyempurnaan pengelolaan file CV dan keamanan penyimpanan.

Dokumen ini menjadi acuan arsitektur berdasarkan struktur dan konfigurasi implementasi proyek KerjaYuk saat ini.