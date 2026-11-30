# CI/CD Jenkins KerjaYuk

Job `KerjaYuk-Deploy` mengambil `Jenkinsfile` dari branch `main` dengan **Pipeline script from SCM**. Push ke `main` setelah merge PR memicu pipeline melalui webhook. Urutan stage yang akan terlihat di Jenkins adalah **Checkout → Test → Build Image → Push Image → Deploy → Smoke Test**.

## Jalankan Jenkins lokal

Jenkins menggunakan image di `jenkins/Dockerfile`, volume persisten, dan Docker Engine yang sama dengan aplikasi. Set `DOCKER_GID` sesuai grup pemilik socket jika berbeda dari `0`. Gunakan daemon dan job yang dikelola tim karena Docker socket memberi akses ke seluruh daemon.

```sh
docker volume create kerjayuk_jenkins_home
docker compose --profile ci up -d --build jenkins
```

Buka <http://localhost:8080/job/KerjaYuk-Deploy/>. Bootstrap membuat job tersebut jika belum ada. Pada konfigurasi job, pilih **Pipeline script from SCM → Git**, masukkan `https://github.com/garda05/KerjaYuk.git`, branch `*/main`, script path `Jenkinsfile`, dan aktifkan **GitHub hook trigger for GITScm polling**. Jika job dibuat sebelum transfer repo, simpan ulang URL SCM dengan pemilik baru agar event webhook cocok dengan job. Repo ini publik, sehingga checkout dapat berjalan tanpa GitHub PAT.

Pada Kiri Windows, jalankan Compose melalui plugin Kiri jika perintah `docker compose` belum terdeteksi. Set `DOCKER_SOCKET_PATH=//var/run/docker.sock` untuk mount socket dan beri grup Jenkins akses ke socket jika engine mengembalikan *permission denied*. Cek dari controller:

```sh
docker exec kerjayuk-jenkins docker version
```

## Jenkins Credentials

| ID | Jenis | Isi |
| --- | --- | --- |
| `dockerhub-credentials` | Username with password | Username Docker Hub dan PAT dengan izin push. Siapkan repositori publik `kerjayuk-api` dan `kerjayuk-nginx` pada namespace tersebut agar deployment dapat menarik image. |
| `kerjayuk-deploy-env` | Secret file | File berdasarkan `.env.example` dengan password PostgreSQL khusus demo. Gunakan password yang sama dengan database jika volume sudah diinisialisasi. |
| `kerjayuk-github-webhook-secret` | Secret text | Dibuat saat startup dan dipakai plugin GitHub untuk memvalidasi signature SHA-256. |

Sebelum menyalakan Ngrok, cek login Jenkins dan buat akun khusus dosen. Pada **Manage Jenkins → Security**, gunakan Matrix Authorization. Beri akun dosen akses **Overall/Read** dan **Job/Read**, serta **Job/Build** pada job demo jika perlu. Daftar akun dan password dosen masuk laporan privat untuk pengumpulan.

## Webhook melalui Ngrok

1. Jalankan `ngrok http 8080` dan salin URL HTTPS aktif.
2. Owner/admin repo membuka **Settings → Webhooks**, lalu menambahkan atau memperbarui hook dengan payload `<URL_HTTPS>/github-webhook/`, content type `application/json`, event **Just the push event**, dan secret yang sama dengan Jenkins. Secret dapat diambil dari file lokal `/var/jenkins_home/secrets/kerjayuk-github-webhook-secret.txt` di container. Bagikan nilainya lewat jalur privat.
3. Merge PR ke `main` lalu buka **Recent Deliveries**. Cocokkan event `push`, respons HTTP 200, commit, dan pemicu **Started by GitHub push** di Console Output. Ping saja belum membuktikan trigger pipeline.
4. Jika memakai URL Ngrok untuk membuka Jenkins saat penilaian, cek login akun dosen dari jendela privat dan jaga tunnel aktif selama sesi.

## Bukti untuk responsi

- **Checkout dan Test.** Cocokkan SHA di console dengan commit GitHub. Jenkins menjalankan Ruff dan pytest serta menerbitkan JUnit dan PDF. Untuk quality gate, jalankan skenario tes gagal di job validasi yang hanya mengambil branch tim, lalu perbaiki dan ulangi. Simpan console build gagal yang berhenti di Test dan build hijau.
- **Build Image dan Push Image.** API dan Nginx masing-masing diberi tag `build-<nomor>-<SHA pendek>` dan `latest`. Cocokkan tag pada Console Output dengan Docker Hub.
- **Deploy dan Smoke Test.** Compose membaca `compose.yaml` dan `compose.deploy.yaml`, menarik tag build dari Docker Hub, dan menunggu ketiga service sehat. Database hanya berada di network internal, dan Nginx tetap hanya menerbitkan port aplikasi di localhost. Smoke test melewati Nginx ke API dan menggagalkan build bila `/health` berbeda dari HTTP 200.
- **Tantangan K09.** Unggah CV demo, catat ID lamaran dan checksum berkas, jalankan redeploy lewat pipeline, lalu unduh lamaran yang sama dan cocokkan checksum. Pipeline mempertahankan project Compose dan named volume. Pembuktian unduhan memerlukan endpoint unduh dari backend.

Referensi konfigurasi [Jenkins Pipeline](https://www.jenkins.io/doc/book/pipeline/jenkinsfile/), [plugin GitHub](https://plugins.jenkins.io/github/), [Docker Compose](https://docs.docker.com/reference/compose-file/merge/), dan [Kiri CLI](https://docs.runkiri.com/cli/).
