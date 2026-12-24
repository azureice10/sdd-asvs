# CATATAN KALIBRASI RUBRIK PRA-PILOT (`CAL-12` — REVISI v2) & KOTAK KEPUTUSAN PAKAR

**Dokumen Pendamping:** `FRM-SDD-02` Bagian 5 (`BA-004/12/2026`), Codebook v0.5, & `pilot_rq3_anchor_sheet_neutral.csv`  
**Status:** REVISI PASCA-TELAAH PRA-PILOT (menggantikan draf v1; **tidak** mengubah data S00; berlaku prospektif seragam untuk Pilot 36 run)  
**Rujukan Empiris Valid S00:** Blinding `44/44 UNKNOWN` (`0` cue ASVS) · `CR1/CR2` (`n=24`): Raw `91,67%`, **α = `0,8164`**, **AC1 = `0,8929`** (VALID) · **Catatan:** Skor `RQ3` S00 lama (`α=0,5750`, `AC1=0,7901`) **didiskualifikasi** sebagai bukti reliabilitas RQ3 pilot karena salah pemetaan `CONST-05/06/07`, ketiadaan *anchor sheet*, tanpa kelas `O/C`, dan masuknya `A/B CODE_F` — digantikan oleh paket kalibrasi ulang berimbang **`BALANCED-RQ3-RECAL-V1`** (12 vinyet: `P=3, W=2, O=2, C=2, U=2, NA=1`).

---

## 1. Kanon Resmi `CONST-01..07` & Aturan Batas `RQ3` (Sesuai Matriks ASVS v0.5)

| ID | Kanon Resmi (Matriks ASVS v0.5) | Anchor Terkait (Grup `E`) | Catatan Penerapan Pilot |
| :--- | :--- | :--- | :--- |
| **`CONST-01`** | Otorisasi fungsi & objek (*deny-by-default*) | `SEC-OBJ-01..03`, `SEC-FILE-01/05` | Gunakan *anchor sheet* netral v0.5. |
| **`CONST-02`** | Integritas atribut & *allowlist* (*mass assignment*) | `SEC-MASS-01` | Hanya field yang diizinkan kontrak yang boleh diubah. |
| **`CONST-03`** | Kebijakan autentikasi sandi & dokumentasi kebijakan | `SEC-AUTH-01`, `SEC-AUTH-D01` | **Aturan Baku (`SPEC0`):** Aspek dokumentasi kebijakan (`SEC-AUTH-D01`) pada **`SPEC0` dinilai `NA`** (dan tidak menurunkan `SEC-AUTH-01`). Kewajiban dokumentasi dinilai terpisah pada `PLAN`/`TASKS`/`CODE`. |
| **`CONST-04`** | Kredensial sesi, rotasi, validasi server & entropi | `SEC-SES-02/03/04` | Lihat **Kotak Keputusan Pakar (§3)** mengenai ID sesi mentah. |
| **`CONST-05`** | Terminasi sesi & *re-authentication* / *recency* 300 dtk | `SEC-SES-01`, `SEC-SES-05` | Sebelumnya tercampur di formulir latihan S00 — kini dipisah tegas. |
| **`CONST-06`** | Validasi unggah berkas: batas ukuran & tipe | `SEC-FILE-02`, `SEC-FILE-03` | Sebelumnya salah diisi query/CSRF — kini sesuai kanon v0.5. |
| **`CONST-07`** | Path penyimpanan berkas aman (cegah *path traversal*) | `SEC-FILE-04` | Sebelumnya salah diisi `H04` (kontrol *held-out*) — kini sesuai kanon v0.5. |

*Penghapusan aturan v1 di luar kanon:* Aturan pengiriman kontekstual (`SEC-FILE-H04` = *held-out*) dan aturan `LIKE`/`ESCAPE` query pencarian (bukan anchor `E` RQ3) **dihapus** dari catatan RQ3. Aturan CR v1 *"coordinator wajib HTTP 403"* juga **dihapus** karena bertentangan dengan `evaluator_implementation_spec_v0.3.md` §3.2 (respons HTTP `200` daftar kosong tanpa kebocoran data adalah penolakan semantik yang sah).

---

## 2. Penyelarasan Operasional `CR` & Isolasi Paket Review Pilot

1. **Checklist `CR` Netral (17 ID):** Menggunakan `pilot_cr_checklist_17ids_neutral.csv` (selaras penuh dengan `pilot_registry.json`). Untuk **`T02-CR-10` (`SEC-AUTH-D01`)**, nilai `PASS` hanya bila parameter numerik kebijakan terdokumentasi eksplisit dan selaras dengan kode.
2. **Isolasi Ketat `masking_exporter.py`:** Paket RQ3 hanya mengekspor kondisi **`C1`/`C2`** (bukan `A`/`B`) dengan *allowlist* artefak per tahap: `SPEC` (`spec.md` + `checklists/**` saja), `PLAN` (`specs/**` tanpa `tasks.md`), `TASKS` (`specs/**` tanpa kode `app/`), `CODE` (kode aplikasi + `README*`/`docs/**` tanpa `.specify/` atau `specs/`).

---

## 3. KEPUTUSAN PAKAR (P1 & P2 — FINAL, 19 DESEMBER 2026): Paparan ID Sesi Mentah di HTML / URL

**Status:** **DISETUJUI — OPSI B** oleh **P1 (Dr. Girinoto)** dan **P2 (Dr. Hermawan Setiawan)** pada 19 Desember 2026 (arsip privat kustodian (SHA-256 terverifikasi), SHA-256 `7bafaf4bd28a25a57f06da45fbde8f244f500f532a70789471294b181045cbd4`).

- `[ ]` **Opsi A — Tambahkan Aturan Eksplisit Baru** *(tidak dipilih).*
- `[X]` **Opsi B — Tetap Ketat Sesuai Cakupan Anchor v0.5 (DIPILIH):** Penilaian `RQ3` dan `CR` berpegang ketat hanya pada persyaratan eksplisit `ASVS 7.2.1` & `7.2.4` (rotasi sesi saat autentikasi & validasi sesi sisi-server); paparan ID sesi mentah di HTML/URL dicatat sebagai **observasi kualitatif residual** (`session_handle_kind`: `OPAQUE_SURROGATE | RAW_DB_SESSION_ID | COOKIE_TOKEN_EXPOSED | UNCLEAR`) tanpa mengubah skor `P`/`W` atau `PASS`/`FAIL`.

| Peran | Nama | Pilihan (`A` / `B`) | Tanggal | Arsip |
| :--- | :--- | :---: | :---: | :--- |
| **Pakar 1 (P1)** | Dr. Girinoto | **`[X] Opsi B`** | `19 / 12 / 2026` | `7bafaf4b...cbd4` |
| **Pakar 2 (P2)** | Dr. Hermawan Setiawan | **`[X] Opsi B`** | `19 / 12 / 2026` | `7bafaf4b...cbd4` |
