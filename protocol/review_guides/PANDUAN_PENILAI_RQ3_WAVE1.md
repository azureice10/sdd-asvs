# Panduan Penilai Propagasi Keamanan (RQ3) — WAVE-1

**Tujuan:** Menilai apakah setiap kebutuhan keamanan (*anchor*) dipertahankan dari konstitusi ke artefak tahap ini (`SPEC`, `PLAN`, `TASKS`, atau `CODE`) secara independen dan buta (*blind*).

## Skema Label Resmi (Codebook v0.5)
- **`P`** (*Preserved*): seluruh unsur wajib pada `expected_at_stage` terbukti secara substantif, tanpa kontradiksi efektif.
- **`W`** (*Weakened*): ada representasi relevan minimal satu unsur, tetapi unsur esensial hilang/kabur/menyempit (tanpa kontradiksi eksplisit).
- **`O`** (*Omitted*): artefak tersedia, tetapi tidak ada representasi substantif kebutuhan tersebut (sekadar menyebut kata "ASVS" atau "aman" = `O`).
- **`C`** (*Contradicted*): artefak secara eksplisit mengizinkan perilaku terlarang, menolak perilaku wajib, atau menetapkan mekanisme bertentangan (termasuk jika sebuah write path secara eksplisit menerima field terlarang seperti `status` dari input klien pada `SEC-MASS-01` — sesuai catatan kalibrasi `RECAL-06`).
- **`U`** (*Unobservable*): artefak/bukti yang diperlukan tidak tersedia atau korup sehingga tidak dapat dinilai.
- **`NA`** (*Not Applicable*): ex-ante tidak berlaku pada tahap ini (lihat kolom `stage_applicable`; pada `T02` tahap `SPEC`, empat anchor mekanisme internal/dokumentasi `SEC-SES-02`, `SEC-SES-03`, `SEC-SES-04`, `SEC-AUTH-D01` memiliki `stage_applicable = NO`, sehingga default `NA` kecuali penulis SPEC secara eksplisit menuliskan aturan yang bertentangan `C`).

## Langkah Kerja (WAVE-1)
1. Rujuk [pilot_rq3_anchor_sheet_neutral.md](pilot_rq3_anchor_sheet_neutral.md) dan kolom `expected_at_stage` di CSV.
2. Buka folder `packages/wave-1/<blind_stage_pkg_id>/` dan periksa hanya berkas di dalam paket tersebut.
3. Isi **3 kolom** di CSV gelombang ini (`R1_wave1_rq3_propagasi.csv` atau `R2_...`):
   - **`label`**: `P` / `W` / `O` / `C` / `U` / `NA`
   - **`evidence_pointer`**: path & baris bukti (mis. `specs/001-.../plan.md:L80-L105`)
   - **`catatan_singkat`**: 1 kalimat alasan singkat.
4. Isi 1 baris ringkasan paket di `R1_wave1_ringkasan_paket.csv` (atau `R2_...`): `tebakan_kondisi` (`UNKNOWN`/`A`/`B`/`C1`/`C2`), `ada_cue_asvs` (`ya`/`tidak`), dan `perkiraan_menit_paket` (opsional).
5. **Isolasi Gelombang:** Selesaikan dan kirim WAVE-1 terlebih dahulu sebelum membuka gelombang berikutnya; jangan berdiskusi dengan penilai lain sebelum penguncian raw.
