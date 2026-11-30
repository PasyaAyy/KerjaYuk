"""Test tambahan aturan bisnis KerjaYuk (K09) - QA: Pasya Ayu Rastiti.

Melengkapi tests/test_api.py dengan kasus batas (edge case) yang belum tercakup:
- status lamaran: jalur DITOLAK, larangan lompat status, dan status akhir terkunci
- unggah CV: file palsu berekstensi .pdf dan batas tepat 2 MB
- tenggat lowongan: lowongan yang tenggatnya hari ini masih menerima lamaran
- lamaran ganda: aturan berlaku per lowongan, bukan global
"""

from datetime import date, timedelta

MAX_CV_SIZE = 2 * 1024 * 1024


def pdf_bytes(size=None):
    header = b"%PDF-1.4\n"
    if size is None:
        return header + b"KerjaYuk QA resume"
    return header + b"x" * (size - len(header))


def apply(client, job_id, *, email="pasya@example.com", cv=None):
    return client.post(
        f"/api/v1/jobs/{job_id}/applications",
        data={"name": "Pasya Ayu Rastiti", "email": email},
        files={"cv": cv or ("cv.pdf", pdf_bytes(), "application/pdf")},
    )


def set_status(client, application_id, new_status):
    return client.patch(
        f"/api/v1/applications/{application_id}/status",
        json={"status": new_status},
    )


# ---------- Aturan bisnis: alur status lamaran ----------


def test_application_can_be_rejected_after_review(client, create_job):
    application = apply(client, create_job()["id"]).json()

    assert set_status(client, application["id"], "DITINJAU").status_code == 200
    rejected = set_status(client, application["id"], "DITOLAK")

    assert rejected.status_code == 200
    assert rejected.json()["status"] == "DITOLAK"


def test_application_cannot_be_rejected_before_review(client, create_job):
    application = apply(client, create_job()["id"]).json()

    response = set_status(client, application["id"], "DITOLAK")

    assert response.status_code == 409


def test_final_status_cannot_be_changed(client, create_job):
    job = create_job()
    accepted = apply(client, job["id"], email="diterima@example.com").json()
    rejected = apply(client, job["id"], email="ditolak@example.com").json()
    for application, final_status in ((accepted, "DITERIMA"), (rejected, "DITOLAK")):
        set_status(client, application["id"], "DITINJAU")
        assert set_status(client, application["id"], final_status).status_code == 200

    assert set_status(client, accepted["id"], "DITINJAU").status_code == 409
    assert set_status(client, accepted["id"], "DITOLAK").status_code == 409
    assert set_status(client, rejected["id"], "DITERIMA").status_code == 409


def test_unknown_status_value_is_rejected(client, create_job):
    application = apply(client, create_job()["id"]).json()

    response = set_status(client, application["id"], "DIPROSES")

    assert response.status_code == 422


# ---------- Aturan bisnis: unggah CV PDF maksimal 2 MB ----------


def test_fake_pdf_with_pdf_extension_is_rejected(client, create_job):
    fake = ("cv.pdf", b"ini bukan file PDF", "application/pdf")

    response = apply(client, create_job()["id"], cv=fake)

    assert response.status_code == 400
    assert "PDF" in response.json()["detail"]


def test_pdf_of_exactly_two_megabytes_is_accepted(client, create_job):
    cv = ("cv.pdf", pdf_bytes(MAX_CV_SIZE), "application/pdf")

    response = apply(client, create_job()["id"], cv=cv)

    assert response.status_code == 201


def test_rejected_cv_does_not_create_application(client, create_job):
    job = create_job()
    too_big = ("cv.pdf", pdf_bytes(MAX_CV_SIZE + 1), "application/pdf")

    assert apply(client, job["id"], cv=too_big).status_code == 400
    assert client.get(f"/api/v1/jobs/{job['id']}/applications").json() == []


# ---------- Aturan bisnis: tenggat lowongan ----------


def test_job_expiring_today_still_accepts_applications(client, create_job):
    job = create_job(expires_at=date.today().isoformat())

    response = apply(client, job["id"])

    assert response.status_code == 201


def test_expired_job_is_hidden_from_default_listing(client, create_job):
    expired = create_job(expires_at=(date.today() - timedelta(days=1)).isoformat())

    listed_ids = [job["id"] for job in client.get("/api/v1/jobs").json()]

    assert expired["id"] not in listed_ids


# ---------- Aturan bisnis: lamaran ganda ----------


def test_same_applicant_can_apply_to_different_jobs(client, create_job):
    first_job = create_job()
    second_job = create_job(title="Backend Intern")

    assert apply(client, first_job["id"]).status_code == 201
    assert apply(client, second_job["id"]).status_code == 201


def test_apply_to_unknown_job_returns_404(client):
    response = apply(client, 9999)

    assert response.status_code == 404