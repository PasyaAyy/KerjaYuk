# Dokumentasi Backend API KerjaYuk



## 1. Gambaran Umum



Backend KerjaYuk menggunakan FastAPI sebagai REST API dan SQLAlchemy untuk berinteraksi dengan database.



Seluruh endpoint utama menggunakan prefix `/api/v1`.



Dokumentasi interaktif:

- Swagger UI: `http://localhost:8000/docs`

- Health Check: `http://localhost:8000/health`



## 2. Endpoint Perusahaan



| Method | Endpoint | Fungsi |

|---|---|---|

| GET | `/api/v1/companies` | Menampilkan seluruh perusahaan |

| POST | `/api/v1/companies` | Membuat perusahaan |

| GET | `/api/v1/companies/{company_id}` | Melihat detail perusahaan |

| PATCH | `/api/v1/companies/{company_id}` | Memperbarui perusahaan |

| DELETE | `/api/v1/companies/{company_id}` | Menghapus perusahaan |



Nama perusahaan wajib diisi dengan panjang 1–200 karakter. Lokasi, deskripsi, dan website bersifat opsional. Website harus berupa URL valid.



## 3. Endpoint Lowongan Kerja



| Method | Endpoint | Fungsi |

|---|---|---|

| GET | `/api/v1/jobs` | Menampilkan dan mencari lowongan |

| POST | `/api/v1/jobs` | Membuat lowongan |

| GET | `/api/v1/jobs/{job_id}` | Melihat detail lowongan |

| PATCH | `/api/v1/jobs/{job_id}` | Memperbarui lowongan |

| DELETE | `/api/v1/jobs/{job_id}` | Menghapus lowongan |



Parameter pencarian:

- `q`: mencari judul atau deskripsi.

- `location`: memfilter lokasi.

- `employment_type`: memfilter jenis pekerjaan.

- `include_expired`: menyertakan lowongan kedaluwarsa jika bernilai true.



Jenis pekerjaan:

- `MAGANG`

- `PARUH_WAKTU`

- `PENUH_WAKTU`



Secara default, lowongan kedaluwarsa tidak ditampilkan. Perusahaan yang dipilih harus tersedia di database.



## 4. Endpoint Lamaran



| Method | Endpoint | Fungsi |

|---|---|---|

| POST | `/api/v1/jobs/{job_id}/applications` | Mengirim lamaran |

| GET | `/api/v1/jobs/{job_id}/applications` | Melihat daftar lamaran |



Pengiriman lamaran menggunakan `multipart/form-data`:

- `name`: nama pelamar.

- `email`: alamat email.

- `cv`: dokumen CV PDF.



Aturan validasi:

1. Lowongan harus tersedia dan belum kedaluwarsa.

2. Format email harus valid.

3. Lamaran duplikat pada lowongan yang sama ditolak.

4. CV harus memiliki content type `application/pdf`.

5. Isi file harus memiliki signature `%PDF-`.

6. Ukuran CV maksimal 2 MB.



File CV disimpan menggunakan nama unik berbasis UUID. Lokasi penyimpanan dapat diatur melalui environment variable `CV_STORAGE_PATH`.



## 5. Pengelolaan Status Lamaran



Endpoint:



`PATCH /api/v1/applications/{application_id}/status`



Status lamaran:

- `DIKIRIM`

- `DITINJAU`

- `DITERIMA`

- `DITOLAK`



Alur perubahan status:



```text

DIKIRIM

&#x20;  |

&#x20;  v

DITINJAU

&#x20;  |

&#x20;  +------> DITERIMA

&#x20;  |

&#x20;  +------> DITOLAK

```



Perubahan status harus mengikuti alur tersebut. Transisi yang tidak valid menghasilkan HTTP 409.



## 6. Kode Respons HTTP



| Kode | Keterangan |

|---|


