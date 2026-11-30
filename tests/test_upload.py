"""Upload module: 6 common upload widgets found on application sites."""
from pathlib import Path

import pytest
from docx import Document
from playwright.sync_api import sync_playwright

from jobagent.upload.uploader import parse_accept, prepare_file, upload_file

FIX = Path(__file__).parent / "fixtures"


@pytest.fixture(scope="module")
def browser():
    with sync_playwright() as p:
        b = p.chromium.launch()
        yield b
        b.close()


@pytest.fixture
def page(browser):
    pg = browser.new_page()
    yield pg
    pg.close()


@pytest.fixture
def files(tmp_path):
    d = Document()
    d.add_paragraph("test resume")
    docx = tmp_path / "AlexChen_TestRole_TestCo.docx"
    d.save(docx)
    png = tmp_path / "photo.png"
    png.write_bytes(bytes.fromhex("89504e470d0a1a0a0000000d4948445200000001000000010806000000"
                                  "1f15c4890000000d49444154789c6360000002000154a24f5d0000000049454e44ae426082"))
    return {"docx": docx, "png": png}


def status(page, frame=None):
    return (frame or page).locator("#status").inner_text()


def test_hidden_input_pick_by_hint(page, files):
    page.goto((FIX / "hidden.html").as_uri())
    r = upload_file(page, files["docx"], hint="简历 resume")
    assert r.ok and r.strategy == "input"
    assert page.evaluate("document.getElementById('cv').files.length") == 1
    assert page.evaluate("document.getElementById('photo').files.length") == 0
    r2 = upload_file(page, files["png"], hint="证件照 photo")
    assert r2.ok and page.evaluate("document.getElementById('photo').files.length") == 1


def test_iframe(page, files):
    page.goto((FIX / "iframe.html").as_uri())
    page.wait_for_timeout(300)
    r = upload_file(page, files["docx"], hint="简历")
    assert r.ok
    assert "已上传" in page.frames[1].locator("#status").inner_text()


def test_shadow_dom(page, files):
    page.goto((FIX / "shadow.html").as_uri())
    r = upload_file(page, files["docx"], hint="简历")
    assert r.ok and "已上传" in status(page)


def test_dynamic_button_file_chooser(page, files):
    page.goto((FIX / "button.html").as_uri())
    r = upload_file(page, files["docx"], trigger_text="点击上传附件")
    assert r.ok and r.strategy == "file_chooser" and "已上传" in status(page)


def test_dropzone(page, files):
    page.goto((FIX / "dropzone.html").as_uri())
    r = upload_file(page, files["docx"], dropzone_selector="#dz")
    assert r.ok and r.strategy == "dropzone" and files["docx"].name in status(page)


def test_pdf_only_auto_convert(page, files):
    page.goto((FIX / "pdf_only.html").as_uri())
    r = upload_file(page, files["docx"], hint="简历")
    assert r.ok and r.file.endswith(".pdf") and ".pdf" in status(page)


def test_nothing_found_reports(page, files):
    page.set_content("<p>没有上传框</p>")
    r = upload_file(page, files["docx"])
    assert not r.ok and "No upload field" in r.detail


def test_accept_and_size(files):
    assert parse_accept(".pdf,application/pdf") == {".pdf"}
    assert ".png" in parse_accept("image/*")
    with pytest.raises(ValueError):
        prepare_file(files["png"], ".pdf")
    with pytest.raises(ValueError):
        prepare_file(files["docx"], None, max_mb=0.000001)
