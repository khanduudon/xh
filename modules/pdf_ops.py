#========[ PDF ka asli kaam : yahan Telegram ka koi code nahi hai ]=======
import io, os, html, random, zipfile, subprocess, requests, pymupdf
from urllib.parse import urlsplit
from PIL import Image, ImageOps
from pypdf import PdfReader, PdfWriter
from reportlab.pdfgen import canvas
from reportlab.lib.colors import Color
from reportlab.pdfbase.pdfmetrics import stringWidth
from modules.vars import ILOVEPDF_PUBLIC, ILOVEPDF_SECRET

IMG, TXT, DOC = (".jpg", ".jpeg", ".png", ".bmp", ".gif", ".tiff", ".webp"), (".txt", ".md"), (".doc", ".docx", ".odt", ".rtf")

#========[ password wali PDF ke liye alag error ]=======
class PasswordProtectedPDFError(ValueError): pass

#========[ input file ke naam se output ka path banata hai ]=======
def out_path(src, out_dir, suffix, ext=".pdf"): return os.path.join(out_dir, os.path.splitext(os.path.basename(src))[0][:80] + suffix + ext)

#========[ writer ko file me save karta hai ]=======
def save(writer, path):
    with open(path, "wb") as f: writer.write(f)
    return path

#========[ kai files ko ek zip me daalta hai ]=======
def make_zip(files, path):
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        for f in files: z.write(f, os.path.basename(f))
    return path

#========[ Ghostscript se PDF compress karta hai ]=======
def compress(files, out_dir, arg):
    src = files[0]; out = out_path(src, out_dir, "_compressed")
    subprocess.run(["gs", "-q", "-dSAFER", "-sDEVICE=pdfwrite", "-dCompatibilityLevel=1.4", "-dPDFSETTINGS=/screen", "-dNOPAUSE", "-dBATCH", f"-sOutputFile={out}", src], check=True, timeout=600)
    old, new = os.path.getsize(src) / 1048576, os.path.getsize(out) / 1048576
    return out, f"𝗢𝗿𝗶𝗴𝗶𝗻𝗮𝗹: `{old:.2f} MB`\n𝗥𝗲𝗱𝘂𝗰𝗲𝗱: `{old - new:.2f} MB ({(old - new) * 100 / old:.1f}%)`"

#========[ kai PDFs ko jodta hai ]=======
def merge(files, out_dir, arg):
    writer = PdfWriter()
    for f in files: writer.append(f)
    return save(writer, os.path.join(out_dir, "merged.pdf")), f"𝗙𝗶𝗹𝗲𝘀: `{len(files)}`"

#========[ diye gaye page numbers ko alag PDFs me nikalta hai ]=======
def pick(reader, numbers, out_dir):
    outs = []
    for n in numbers:
        writer = PdfWriter(); writer.add_page(reader.pages[n - 1])
        outs.append(save(writer, os.path.join(out_dir, f"page_{n}.pdf")))
    return outs

#========[ har page alag karke zip banata hai ]=======
def split(files, out_dir, arg):
    reader = PdfReader(files[0]); pages = pick(reader, range(1, len(reader.pages) + 1), out_dir)
    return make_zip(pages, os.path.join(out_dir, "pages.zip")), f"𝗣𝗮𝗴𝗲𝘀: `{len(pages)}`"

#========[ '1-3,5' jaise range ke pages nikalta hai ]=======
def extract(files, out_dir, spec):
    reader = PdfReader(files[0]); total, picks = len(reader.pages), set()
    if spec.strip().lower() == "all": return save(PdfWriter(clone_from=reader), os.path.join(out_dir, "extracted.pdf")), ""
    #------------- [range ko page numbers me badal rahe hai, galat hissa skip]----------
    for part in spec.split(","):
        a, _, b = part.strip().partition("-")
        try: picks.update(range(max(1, int(a)), min(total, int(b or a)) + 1))
        except ValueError: continue
    if not picks: return None, "Koi valid page number nahi mila."
    pages = pick(reader, sorted(picks), out_dir)
    return (pages[0] if len(pages) == 1 else make_zip(pages, os.path.join(out_dir, "extracted_pages.zip"))), f"𝗣𝗮𝗴𝗲𝘀: `{len(pages)}`"

#========[ text file ko PDF banata hai (Hindi aur dusri bhasha bhi) ]=======
def text_to_pdf(src, out):
    with open(src, encoding="utf-8", errors="replace") as f: body = html.escape(f.read())
    story = pymupdf.Story(f"<pre style='white-space: pre-wrap; font-size: 11px'>{body}</pre>")
    writer, page, more = pymupdf.DocumentWriter(out), pymupdf.paper_rect("a4"), 1
    while more: device = writer.begin_page(page); more, _ = story.place(page + (36, 36, -36, -36)); story.draw(device); writer.end_page()
    writer.close()
    return out

#========[ Word ko PDF : iLovePDF keys ho to API, warna LibreOffice ]=======
def word_to_pdf(src, out_dir):
    out = out_path(src, out_dir, "")
    if ILOVEPDF_PUBLIC and ILOVEPDF_SECRET: return ilovepdf(src, out)
    subprocess.run(["soffice", "-env:UserInstallation=file://" + os.path.abspath(out_dir) + "/lo", "--headless", "--convert-to", "pdf", "--outdir", out_dir, src], check=True, timeout=300, stdout=subprocess.DEVNULL)
    if not os.path.exists(out): raise RuntimeError("LibreOffice conversion failed")
    return out

#========[ iLovePDF API : auth -> start -> upload -> process -> download ]=======
def ilovepdf(src, out):
    #========[ API request, error ho to exception ]=======
    def call(method, url, **kw): r = requests.request(method, url, timeout=300, **kw); r.raise_for_status(); return r
    base = "https://api.ilovepdf.com/v1"
    head = {"Authorization": "Bearer " + call("post", base + "/auth", json={"public_key": ILOVEPDF_PUBLIC, "secret_key": ILOVEPDF_SECRET}).json()["token"]}
    task = call("get", base + "/start/officepdf", headers=head).json(); api = f"https://{task['server']}/v1"
    with open(src, "rb") as f: name = call("post", api + "/upload", headers=head, data={"task": task["task"]}, files={"file": f}).json()["server_filename"]
    call("post", api + "/process", headers=head, json={"task": task["task"], "tool": "officepdf", "files": [{"server_filename": name, "filename": os.path.basename(src)}]})
    with open(out, "wb") as f: f.write(call("get", f"{api}/download/{task['task']}", headers=head).content)
    return out

#========[ image / text / word / pdf : jo bhi aaye PDF banake ek me jodta hai ]=======
def to_pdf(files, out_dir, arg):
    parts = []
    for i, f in enumerate(files):
        ext, part = os.path.splitext(f)[1].lower(), out_path(f, out_dir, f"_{i}")
        if ext == ".pdf": parts.append(f)
        elif ext in DOC: parts.append(word_to_pdf(f, os.path.dirname(f)))
        elif ext in TXT: parts.append(text_to_pdf(f, part))
        else:
            with Image.open(f) as im: ImageOps.exif_transpose(im).convert("RGB").save(part)
            parts.append(part)
    if len(parts) == 1: return parts[0], ""
    return merge(parts, out_dir, arg)[0], f"𝗙𝗶𝗹𝗲𝘀: `{len(parts)}`"

#========[ PDF ko Word (.docx) banata hai ]=======
def pdf_to_word(files, out_dir, arg):
    from pdf2docx import Converter
    out = out_path(files[0], out_dir, "", ".docx"); cv = Converter(files[0])
    try: cv.convert(out)
    finally: cv.close()
    return out, ""

#========[ PDF par password lagata hai ]=======
def add_password(files, out_dir, password):
    writer = PdfWriter(clone_from=PdfReader(files[0])); writer.encrypt(password, algorithm="AES-256")
    #------------- [password caption me bhi jayega, taaki reply aur dump dono me dikhe]----------
    return save(writer, out_path(files[0], out_dir, "_protected")), f"𝗣𝗮𝘀𝘀𝘄𝗼𝗿𝗱: `{password}`"

#========[ sahi password se PDF unlock karta hai ]=======
def remove_password(files, out_dir, password):
    reader = PdfReader(files[0])
    if reader.is_encrypted and not reader.decrypt(password): return None, "❌ Password galat hai."
    return save(PdfWriter(clone_from=reader), out_path(files[0], out_dir, "_unlocked")), ""

#========[ har page par tirchha, repeat hone wala watermark ]=======
def watermark(files, out_dir, text):
    writer = PdfWriter(clone_from=PdfReader(files[0]))
    for page in writer.pages:
        page.transfer_rotation_to_content()
        w, h, packet = float(page.mediabox.width), float(page.mediabox.height), io.BytesIO()
        c = canvas.Canvas(packet, pagesize=(w, h)); c.setFillColor(Color(.4, .4, .4, alpha=.15))
        #------------- [text lamba ho to font chhota kar rahe hai]----------
        size = max(10, min(36, 36 * w * .35 / max(1, stringWidth(text, "Helvetica-Bold", 36))))
        c.setFont("Helvetica-Bold", size); c.rotate(random.uniform(30, 50))
        for x in range(-int(h), int(w + h), int(w / 2.3) or 1):
            for y in range(-int(h), int(w + h), int(h / 2.8) or 1): c.drawCentredString(x, y, text)
        c.save(); page.merge_page(PdfReader(packet).pages[0])
    return save(writer, out_path(files[0], out_dir, "_watermarked")), ""

#========[ http/https URL sahi hai ya nahi check karta hai ]=======
def validate_http_url(value):
    url = value.strip() if isinstance(value, str) else ""
    if not url or any(ch.isspace() for ch in url): return None
    try: p = urlsplit(url); host, _ = p.hostname, p.port
    except ValueError: return None
    return url if p.scheme.lower() in ("http", "https") and host else None

#========[ PDF kholta hai, password ho to error deta hai ]=======
def open_pdf(path):
    doc = pymupdf.open(path)
    if doc.needs_pass and not doc.authenticate(""): doc.close(); raise PasswordProtectedPDFError
    return doc

#========[ har page ke purane links hata kar poore page par ek URL lagata hai ]=======
def add_full_page_url(src, url, out):
    if not (url := validate_http_url(url)): raise ValueError("Invalid HTTP(S) URL")
    with open_pdf(src) as doc:
        for page in doc:
            for link in page.get_links(): page.delete_link(link)
            page.insert_link({"kind": pymupdf.LINK_URI, "from": page.rect * page.derotation_matrix, "uri": url})
        doc.save(out, garbage=3, deflate=True)
    return out

#========[ bahar ke URL links hata kar kitne hate wo batata hai ]=======
def remove_external_urls(src, out):
    removed = 0
    with open_pdf(src) as doc:
        for page in doc:
            for link in page.get_links():
                if link["kind"] == pymupdf.LINK_URI: page.delete_link(link); removed += 1
        if removed: doc.save(out, garbage=4, deflate=True)
    return removed

#========[ matching text mitata hai, links ko bacha kar ]=======
def remove_matching_text(src, out, text):
    if not text or not text.strip(): raise ValueError("Matching text cannot be empty")
    removed = 0
    with open_pdf(src) as doc:
        for page in doc:
            if not (matches := page.search_for(text, flags=pymupdf.TEXT_PRESERVE_WHITESPACE | pymupdf.TEXT_PRESERVE_LIGATURES)): continue
            links = page.get_links()
            for rect in matches: page.add_redact_annot(rect + (-.1, 0, .1, 0), fill=False, cross_out=False)
            page.apply_redactions(images=pymupdf.PDF_REDACT_IMAGE_NONE, graphics=pymupdf.PDF_REDACT_LINE_ART_REMOVE_IF_COVERED, text=pymupdf.PDF_REDACT_TEXT_REMOVE)
            #------------- [redaction me jo links ud gaye unhe wapas laga rahe hai]----------
            page = doc.reload_page(page); left = {l["xref"] for l in page.get_links()}
            for link in links:
                if link["xref"] not in left: page.insert_link(link)
            removed += len(matches)
        if removed: doc.save(out, garbage=4, deflate=True)
    return removed

#========[ menu option 14 : URL add ]=======
def link_add(files, out_dir, url):
    if not validate_http_url(url): return None, "❌ Poora http:// ya https:// URL bhejo."
    return add_full_page_url(files[0], url, out_path(files[0], out_dir, "_linked")), ""

#========[ menu option 15 : URL remove ]=======
def link_remove(files, out_dir, arg):
    out = out_path(files[0], out_dir, "_unlinked"); n = remove_external_urls(files[0], out)
    return (out, f"Links removed: `{n}`") if n else (None, "Koi external URL link nahi mila.")

#========[ menu option 16 : matching text remove ]=======
def text_remove(files, out_dir, text):
    out = out_path(files[0], out_dir, "_text_removed"); n = remove_matching_text(files[0], out, text)
    return (out, f"Text removed: `{n}`") if n else (None, "Matching text nahi mila.")
