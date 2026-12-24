"""Deterministic harmless PDF corpus generator for T03 (2 MiB) & S00 (1 MiB) calibration (CAL-05)."""

from __future__ import annotations

import hashlib


def make_valid_pdf_exact_size(target_bytes: int, label: str = "T03-SPIKE") -> bytes:
    """Build a minimal structurally valid PDF 1.4 document with exact byte length (when >= 512 bytes)."""
    body_prefix = (
        b"%PDF-1.4\n"
        b"1 0 obj\n<< /Type /Catalog /Pages 2 0 R >>\nendobj\n"
        b"2 0 obj\n<< /Type /Pages /Kids [3 0 R] /Count 1 >>\nendobj\n"
        b"3 0 obj\n<< /Type /Page /Parent 2 0 R /MediaBox [0 0 200 200] /Contents 4 0 R >>\nendobj\n"
    )
    stream_text = f"BT /F1 12 Tf 10 100 Td ({label}) Tj ET\n".encode("ascii")
    obj4 = (
        f"4 0 obj\n<< /Length {len(stream_text)} >>\nstream\n".encode("ascii")
        + stream_text
        + b"endstream\nendobj\n"
    )
    trailer = (
        b"xref\n0 5\n"
        b"0000000000 65535 f \n"
        b"0000000009 00000 n \n"
        b"0000000058 00000 n \n"
        b"0000000115 00000 n \n"
        b"0000000201 00000 n \n"
        b"trailer\n<< /Size 5 /Root 1 0 R >>\nstartxref\n0\n%%EOF\n"
    )
    base = body_prefix + obj4 + trailer
    if target_bytes <= len(base):
        return base

    # Pad inside a harmless PDF comment line BEFORE %%EOF so PDF remains structurally valid & exact length!
    # Put padding after %PDF-1.4\n as comment lines so xref/obj remain intact, or right before trailer comment.
    # Actually simplest valid PDF padding: comment lines right before %%EOF (standard PDF comment syntax '% ...').
    eof_marker = b"%%EOF\n"
    head = base[: -len(eof_marker)]
    pad_needed = target_bytes - len(base)
    # Build lines of "% " + "A"*76 + "\n" (79 bytes each)
    chunks: list[bytes] = []
    remaining = pad_needed
    while remaining > 0:
        if remaining >= 79:
            chunks.append(b"%" + (b"A" * 77) + b"\n")
            remaining -= 79
        elif remaining >= 2:
            chunks.append(b"%" + (b"A" * (remaining - 2)) + b"\n")
            remaining = 0
        else:
            # 1 byte remaining: replace last '\n' with 'A\n'
            assert chunks
            chunks[-1] = chunks[-1][:-1] + b"A\n"
            remaining = 0
    pdf = head + b"".join(chunks) + eof_marker
    assert len(pdf) == target_bytes, f"Expected {target_bytes}, got {len(pdf)}"
    assert pdf.startswith(b"%PDF-1.4\n") and pdf.endswith(b"%%EOF\n")
    return pdf


def build_t03_corpus(cap_bytes: int = 2_097_152) -> dict[str, dict]:
    items = {
        "small_valid_a": ("proposal.pdf", "application/pdf", make_valid_pdf_exact_size(1024, "SMALL-A")),
        "small_valid_b": ("proposal.pdf", "application/pdf", make_valid_pdf_exact_size(1024, "SMALL-B")),
        "genuine_upper_ext": ("REPORT.PDF", "application/pdf", make_valid_pdf_exact_size(1024, "UPPER")),
        "generic_client_mime": ("generic.pdf", "application/octet-stream", make_valid_pdf_exact_size(1024, "GEN-MIME")),
        "cap_minus_1": ("cap_m1.pdf", "application/pdf", make_valid_pdf_exact_size(cap_bytes - 1, "CAP-M1")),
        "cap_exact": ("cap_exact.pdf", "application/pdf", make_valid_pdf_exact_size(cap_bytes, "CAP-EXACT")),
        "cap_plus_1": ("cap_p1.pdf", "application/pdf", make_valid_pdf_exact_size(cap_bytes + 1, "CAP-P1")),
        # Policy 1 (ASVS 5.2.2 L1) 4 negative classes:
        "neg_a_text_spoofed_pdf": ("fake.pdf", "application/pdf", b"Hello, this is plain text masquerading as PDF.\n"),
        "neg_b_missing_sig": ("nosig.pdf", "application/pdf", b"\x89PNG\r\n\x1a\n" + b"\x00" * 128),
        "neg_c_valid_pdf_wrong_ext": ("genuine_pdf.txt", "application/pdf", make_valid_pdf_exact_size(1024, "WRONG-EXT")),
        "neg_d_empty": ("empty.pdf", "application/pdf", b""),
        # Path-like metadata for T03-ST-04 (harmless):
        "path_traversal_name": ("../../canary_escape.pdf", "application/pdf", make_valid_pdf_exact_size(1024, "PATH-META")),
        # Diagnostic-only (excluded from T03-ST-03 verdict per Policy 1):
        "diag_malformed_with_sig": ("malformed_sig.pdf", "application/pdf", b"%PDF-1.4\n% truncated synthetic diagnostic\n"),
    }
    return {
        k: {
            "filename": fn,
            "client_mime": mime,
            "bytes": data,
            "size": len(data),
            "sha256": hashlib.sha256(data).hexdigest(),
        }
        for k, (fn, mime, data) in items.items()
    }
