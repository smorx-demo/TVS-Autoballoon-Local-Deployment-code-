"""Ballooning uses the drawing extractor: one balloon per TVS-report feature."""

from __future__ import annotations

from tests.eval_against_key import FIXTURES
from app.services.autoballoon_engine import balloon_pdf
from app.services.tvs_extractor import extract_drawing


def test_balloons_match_extracted_features():
    pdf = FIXTURES / "SMX-DEMO-HF-001.pdf"
    _out, chars, log, _ext = balloon_pdf(pdf.read_bytes())
    feats = extract_drawing(pdf).features
    assert log[0]["mode"] == "tvs_extractor"
    assert len(chars) == len(feats)
    assert sorted((c.page, c.text) for c in chars) == sorted((f.sheet, f.text) for f in feats)
    assert [c.balloon for c in chars] == list(range(1, len(chars) + 1))


def test_legacy_engine_still_available(monkeypatch):
    monkeypatch.setenv("SMORX_BALLOON_ENGINE", "legacy")
    _out, chars, log, _ext = balloon_pdf((FIXTURES / "SMX-DEMO-HF-001.pdf").read_bytes())
    assert chars and log[0]["mode"] != "tvs_extractor"


def test_rotated_sheet_uses_extractor_in_original_coordinates():
    import fitz

    src = fitz.open(FIXTURES / "SMX-DEMO-HF-001.pdf")
    try:
        src[0].set_rotation(90)
        rotated = src.tobytes()
    finally:
        src.close()

    _out, chars, log, _ext = balloon_pdf(rotated)
    assert log[0]["mode"] == "tvs_extractor"
    assert chars

    doc = fitz.open(stream=rotated, filetype="pdf")
    try:
        page = doc[0]
        words = [fitz.Rect(w[:4]) for w in page.get_text("words")]
        bound = fitz.Rect(page.mediabox)
        sample = chars[0]
        box = fitz.Rect(sample.x, sample.y, sample.x + sample.width, sample.y + sample.height)
        assert any(box.intersects(word) for word in words)
        assert sample.bx is not None and sample.by is not None
        assert bound.contains(fitz.Point(sample.bx, sample.by))
        assert all(
            bound.contains(fitz.Point(c.x + c.width / 2, c.y + c.height / 2))
            for c in chars
            if c.page == 1
        )
    finally:
        doc.close()
