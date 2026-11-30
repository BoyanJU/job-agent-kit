"""Robust file upload for job-application forms.

Why uploads get stuck, and what this module does about it:
  1. Clicking "Upload" opens the OS file picker, which automation cannot see or control
     -> never click the button; set the <input type=file> directly (strategy 1)
  2. The input is hidden (display:none / opacity 0 / zero size), inside an iframe or a Shadow DOM
     -> search every frame, hidden elements included (open shadow roots are pierced)
  3. No input on the page, only a custom button that creates one in JavaScript
     -> intercept the file chooser and set the file there (strategy 2)
  4. Only a drag-and-drop zone
     -> build a DataTransfer in the page and dispatch dragenter/dragover/drop (strategy 3)
  5. Wrong format or too large (PDF only, <= 2 MB, ...)
     -> check `accept` first; convert .docx to PDF and compress when needed
  6. The value is set but the page does not react
     -> fire input/change events and verify the file name appears on the page
If everything fails: take a screenshot and write a hand-off note for a human. Never retry forever.
"""
from __future__ import annotations

import base64
import mimetypes
import re
import shutil
import subprocess
import tempfile
from dataclasses import dataclass, field
from pathlib import Path

from pypdf import PdfReader, PdfWriter

CHROME_TOOL_LIMIT_MB = 3.8   # per-call limit of some browser-agent upload tools


@dataclass
class UploadResult:
    ok: bool
    strategy: str = ""
    file: str = ""
    detail: str = ""
    tried: list[str] = field(default_factory=list)


# ---------------- before uploading: format and size ----------------

def parse_accept(accept: str | None) -> set[str]:
    """Parse accept=".pdf,application/pdf,image/*" into extensions (empty set = anything)."""
    if not accept:
        return set()
    exts: set[str] = set()
    for part in accept.split(","):
        part = part.strip().lower()
        if not part:
            continue
        if part.startswith("."):
            exts.add(part)
        elif part == "application/pdf":
            exts.add(".pdf")
        elif part in ("application/msword",):
            exts.add(".doc")
        elif "wordprocessingml" in part:
            exts.add(".docx")
        elif part.startswith("image/"):
            exts.update({".jpg", ".jpeg", ".png"} if part == "image/*" else {"." + part.split("/")[1]})
        else:
            ext = mimetypes.guess_extension(part)
            if ext:
                exts.add(ext)
    return exts


def docx_to_pdf(path: Path, outdir: Path | None = None) -> Path:
    soffice = shutil.which("soffice") or shutil.which("libreoffice")
    if not soffice:
        raise RuntimeError("LibreOffice (soffice) is needed to convert .docx to PDF; or save as PDF from Word")
    outdir = outdir or path.parent
    subprocess.run([soffice, "--headless", "--convert-to", "pdf", "--outdir", str(outdir), str(path)],
                   check=True, capture_output=True, timeout=120)
    pdf = outdir / (path.stem + ".pdf")
    if not pdf.exists():
        raise RuntimeError(f"PDF conversion failed: {path}")
    return pdf


def shrink_pdf(path: Path, max_mb: float) -> Path:
    """Compress PDF streams. Resumes are usually < 300 KB; oversized ones usually embed large images."""
    if path.stat().st_size <= max_mb * 1024 * 1024:
        return path
    w = PdfWriter(clone_from=PdfReader(str(path)))
    for page in w.pages:
        page.compress_content_streams()
    w.compress_identical_objects(remove_identicals=True, remove_orphans=True)
    out = path.with_name(path.stem + "_small.pdf")
    with open(out, "wb") as f:
        w.write(f)
    return out


def prepare_file(path: str | Path, accept: str | None = None, max_mb: float = CHROME_TOOL_LIMIT_MB,
                 prefer_pdf: bool = False) -> Path:
    """Return a file that satisfies `accept` and the size limit (converting / compressing if needed)."""
    p = Path(path).expanduser().resolve()
    if not p.exists():
        raise FileNotFoundError(f"File not found: {p}")
    allowed = parse_accept(accept)
    ext = p.suffix.lower()
    need_pdf = (allowed and ext not in allowed and ".pdf" in allowed) or (prefer_pdf and ext in (".docx", ".doc") and (not allowed or ".pdf" in allowed))
    if need_pdf and ext in (".docx", ".doc"):
        p = docx_to_pdf(p, Path(tempfile.mkdtemp()))
        ext = ".pdf"
    if allowed and ext not in allowed:
        raise ValueError(f"This upload field only accepts {sorted(allowed)}; the file is {ext}")
    if p.stat().st_size > max_mb * 1024 * 1024:
        if ext == ".pdf":
            p = shrink_pdf(p, max_mb)
        if p.stat().st_size > max_mb * 1024 * 1024:
            raise ValueError(f"File is {p.stat().st_size/1048576:.1f} MB, over the {max_mb} MB limit")
    return p


# ---------------- on the page: find the upload field and set it ----------------

_FIND_INPUTS_JS = """
() => {
  const out = [];
  const walk = (root) => {
    root.querySelectorAll('*').forEach(el => {
      if (el.tagName === 'INPUT' && el.type === 'file') out.push(el);
      if (el.shadowRoot) walk(el.shadowRoot);
    });
  };
  walk(document);
  return out.map((el, i) => {
    const lab = (el.labels && el.labels[0] && el.labels[0].innerText) || '';
    let ctx = '';
    let p = el.parentElement;
    for (let k = 0; k < 4 && p; k++, p = p.parentElement) {
      ctx = (p.innerText || '').slice(0, 200);
      if (ctx.trim()) break;
    }
    return {index: i, id: el.id, name: el.name, accept: el.accept || '', multiple: el.multiple,
            label: lab, context: ctx, hidden: el.offsetParent === null};
  });
}
"""


def _score(info: dict, hint: str | None) -> int:
    if not hint:
        return 0
    text = " ".join(str(info.get(k, "")) for k in ("id", "name", "label", "context")).lower()
    return sum(3 if w in text else 0 for w in re.split(r"[\s/|,，]+", hint.lower()) if w)


def _verify(frame, name: str, handle) -> bool:
    try:
        if handle is not None and handle.evaluate("el => el.files && el.files.length > 0"):
            return True
    except Exception:
        pass
    try:
        return name in frame.evaluate("() => document.body.innerText")
    except Exception:
        return False


def _fire_events(handle):
    handle.evaluate("el => { el.dispatchEvent(new Event('input', {bubbles:true}));"
                    " el.dispatchEvent(new Event('change', {bubbles:true})); }")


def upload_file(page, path: str | Path, hint: str | None = None, *, trigger_text: str | None = None,
                dropzone_selector: str | None = None, max_mb: float = CHROME_TOOL_LIMIT_MB,
                prefer_pdf: bool = False) -> UploadResult:
    """Put a file into an upload field on the page.

    hint: words that pick the right field when there are several, e.g. "resume cv 简历", "photo 证件照".
    trigger_text: when there is no input, the text of the button that opens the picker (e.g. "Upload").
    dropzone_selector: CSS selector of the drop zone when that is the only option.
    """
    res = UploadResult(ok=False, file=str(path))

    # Strategy 1: set input[type=file] directly (hidden, iframe and Shadow DOM included)
    candidates = []
    for frame in page.frames:
        try:
            infos = frame.evaluate(_FIND_INPUTS_JS)
        except Exception:
            continue
        for info in infos:
            candidates.append((frame, info))
    if candidates:
        candidates.sort(key=lambda fi: _score(fi[1], hint), reverse=True)
        frame, info = candidates[0]
        res.tried.append(f"input#{info['index']}({info['id'] or info['name'] or 'no-id'})")
        try:
            f = prepare_file(path, info["accept"], max_mb, prefer_pdf)
            handle = frame.evaluate_handle(
                """(i) => { const out=[]; const walk=(r)=>{ r.querySelectorAll('*').forEach(el=>{
                     if(el.tagName==='INPUT'&&el.type==='file') out.push(el); if(el.shadowRoot) walk(el.shadowRoot);});};
                     walk(document); return out[i]; }""", info["index"]).as_element()
            handle.set_input_files(str(f))
            _fire_events(handle)
            page.wait_for_timeout(500)
            if _verify(frame, f.name, handle):
                res.ok, res.strategy, res.file = True, "input", str(f)
                res.detail = f"set on upload field ({info['label'] or info['context'][:30]})"
                return res
        except Exception as e:  # noqa: BLE001
            res.detail = f"setting the input failed: {e}"

    # Strategy 2: click the custom button and intercept the file chooser
    if trigger_text:
        res.tried.append(f"file_chooser('{trigger_text}')")
        try:
            f = prepare_file(path, None, max_mb, prefer_pdf)
            with page.expect_file_chooser(timeout=5000) as fc_info:
                page.get_by_text(trigger_text, exact=False).first.click()
            fc_info.value.set_files(str(f))
            page.wait_for_timeout(500)
            if _verify(page.main_frame, f.name, None):
                res.ok, res.strategy, res.file = True, "file_chooser", str(f)
                return res
        except Exception as e:  # noqa: BLE001
            res.detail = f"file chooser failed: {e}"

    # Strategy 3: drop zone - build a DataTransfer and dispatch drop
    if dropzone_selector:
        res.tried.append(f"dropzone({dropzone_selector})")
        try:
            f = prepare_file(path, None, max_mb, prefer_pdf)
            b64 = base64.b64encode(f.read_bytes()).decode()
            mime = mimetypes.guess_type(f.name)[0] or "application/octet-stream"
            page.locator(dropzone_selector).first.evaluate(
                """(el, a) => {
                    const bin = atob(a.b64); const arr = new Uint8Array(bin.length);
                    for (let i = 0; i < bin.length; i++) arr[i] = bin.charCodeAt(i);
                    const file = new File([arr], a.name, {type: a.mime});
                    const dt = new DataTransfer(); dt.items.add(file);
                    for (const t of ['dragenter', 'dragover', 'drop'])
                        el.dispatchEvent(new DragEvent(t, {bubbles: true, cancelable: true, dataTransfer: dt}));
                }""", {"b64": b64, "name": f.name, "mime": mime})
            page.wait_for_timeout(500)
            if _verify(page.main_frame, f.name, None):
                res.ok, res.strategy, res.file = True, "dropzone", str(f)
                return res
        except Exception as e:  # noqa: BLE001
            res.detail = f"dropzone failed: {e}"

    if not res.tried:
        res.detail = "No upload field found on the page; pass trigger_text (button text) or dropzone_selector"
    return res


def handoff(page, res: UploadResult, out_dir: str | Path | None = None) -> Path:
    """Upload failed: screenshot + hand-off note so a human can upload manually."""
    from jobagent.paths import profile_path
    out = Path(out_dir) if out_dir else profile_path("output", "handoff")
    out.mkdir(parents=True, exist_ok=True)
    shot = out / f"upload_fail_{Path(res.file).stem}.png"
    try:
        page.screenshot(path=str(shot), full_page=True)
    except Exception:
        pass
    with open(out / "handoff.md", "a", encoding="utf-8") as fh:
        fh.write(f"- [ ] upload `{Path(res.file).name}` manually | page {page.url} | tried {res.tried} | {res.detail} | screenshot {shot.name}\n")
    return shot
