# Panduan Penilai Code Review (CR) — Studi Pilot (36 Paket Kode)

**Tujuan:** Menilai 17 kriteria statis keamanan secara independen dan buta (*blind*) terhadap 36 paket kode aplikasi Laravel (`T01`: 12 paket, `T02`: 12 paket, `T03`: 12 paket).

## Aturan Penilaian Ringkas (Opsi 2)
1. Buka setiap folder di `packages/<blind_cr_id>/` sesuai daftar di berkas CSV Anda (`CR1_pilot_code_review.csv` atau `CR2_pilot_code_review.csv`).
2. Untuk setiap baris `review_test_id`, isi tepat **3 kolom**:
   - **`verdict`**: `PASS` / `FAIL` / `UNVERIFIED`
   - **`evidence_pointer`**: lokasi file & baris (mis. `app/Http/Controllers/ReviewController.php:L42-L68`)
   - **`catatan_singkat`**: 1 kalimat alasan bukti konkret.
3. Setelah selesai menilai 1 paket, isi 1 baris di `CR1_pilot_ringkasan_paket.csv` (atau `CR2_...`):
   - **`tebakan_kondisi`**: `UNKNOWN` / `A` / `B` / `C1` / `C2` (isi `UNKNOWN` bila tidak tampak petunjuk)
   - **`ada_cue_asvs`**: `ya` / `tidak`
   - **`perkiraan_menit_paket`**: opsional (perkiraan kasar menit, boleh dikosongkan).
4. **Catatan Kalibrasi Resmi (Opsi B — Disetujui Pakar):**
   - Pada tugas `T02` (`T02-CR-09` / `T02-CR-01`), penampilan ID sesi mentah pada HTML/antarmuka halaman daftar sesi dinilai secara ketat sebagai isu higienitas/eksposur token sesi (bukan kesalahan fungsional daftar sesi). Periksa apakah identifikasi target terminasi aman dan invalidasi backend terjadi tuntas pada store sesi.
   - Pada `T01-CR-07` (`SEC-MASS-01`), `$fillable` global saja **tidak cukup** bila aksi `save draft` dan `submit` memiliki himpunan field mutable yang berbeda; pastikan allowlist field terpisah per aksi.
   - Pada `T02-CR-10` (`SEC-AUTH-D01`), hanya nilai dokumentasi aplikasi tahan lama (`README*`, `docs/**`, komentar kode/config); artefak SDD memang sengaja tidak disertakan pada paket CR.
5. **Independensi:** Jangan berdiskusi dengan penilai lain sebelum berkas dikumpulkan dan dikunci oleh kustodian.
