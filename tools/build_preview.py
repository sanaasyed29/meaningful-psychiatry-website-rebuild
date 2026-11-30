"""Build a self-contained copy of _site for the private Claude preview page.

Usage: python3 tools/build_preview.py <dest_dir> <fontawesome_dir>

- copies _site to dest_dir and bundles Font Awesome from fontawesome_dir
  (a folder holding css/all.min.css and webfonts/), since the preview
  cannot load the CDN copy
- rewrites root-relative links (/about-us/) to relative ones
  (../about-us/index.html) so pages work inside the preview
- writes ../preview-home.html (the homepage body, which the preview uses
  as its entry page) next to dest_dir
- swaps the embedded Google Form on Contact for a button, because the
  preview blocks iframes
- prints the published-file list as JSON
"""
import json, os, posixpath, re, shutil, sys

FA_CDN = "https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.5.2/css/all.min.css"
dest, fa_dir = sys.argv[1], sys.argv[2]
site = os.path.join(os.path.dirname(__file__), "..", "_site")

shutil.rmtree(dest, ignore_errors=True)
shutil.copytree(site, dest)
shutil.copytree(fa_dir, os.path.join(dest, "assets/vendor/fa"))

def target_path(url_path):
    p = url_path.lstrip("/")
    if p == "" or url_path.endswith("/") or os.path.isdir(os.path.join(dest, p)):
        p = posixpath.join(p, "index.html") if p else "index.html"
    return p

def rel(from_file, url):
    m = re.match(r"^(/[^#?]*)([?#].*)?$", url)
    if not m or url.startswith("//"):
        return url
    from_dir = posixpath.dirname(posixpath.relpath(from_file, dest).replace(os.sep, "/"))
    return posixpath.relpath(target_path(m.group(1)), from_dir or ".") + (m.group(2) or "")

for d, _, files in os.walk(dest):
    for fn in files:
        f = os.path.join(d, fn)
        if fn.endswith(".html"):
            s = open(f, encoding="utf-8").read().replace(FA_CDN, "/assets/vendor/fa/css/all.min.css")
            s = re.sub(r'((?:href|src|action)=")(/[^"]*)"', lambda m: m.group(1) + rel(f, m.group(2)) + '"', s)
            open(f, "w", encoding="utf-8").write(s)
        elif fn.endswith(".css") and "vendor" not in f:
            s = open(f, encoding="utf-8").read()
            s = re.sub(r'url\("?(/[^")]+)"?\)', lambda m: 'url("' + rel(f, m.group(1)) + '")', s)
            open(f, "w", encoding="utf-8").write(s)

s = open(os.path.join(dest, "index.html"), encoding="utf-8").read()
head = re.search(r"<head>(.*?)</head>", s, re.S).group(1)
body = re.search(r"<body[^>]*>(.*)</body>", s, re.S).group(1)
head = re.sub(r'\s*<meta charset[^>]*>|\s*<meta name="viewport"[^>]*>', "", head)
head = re.sub(r"<title>.*?</title>", "<title>Meaningful Psychiatry Preview</title>", head)
open(os.path.join(dest, "..", "preview-home.html"), "w", encoding="utf-8").write(
    head.strip() + '\n<div class="home">\n' + body + "\n</div>\n")

contact = os.path.join(dest, "contact-us/index.html")
form_url = json.load(open(os.path.join(os.path.dirname(__file__), "..", "src/_data/site.json")))["inquiryFormUrl"]
s = open(contact, encoding="utf-8").read()
s = re.sub(r'<div class="embed-form">\s*<iframe.*?</iframe>\s*</div>', f'''<div class="embed-form" style="padding:40px 24px;text-align:center">
        <p style="margin:0 0 6px;font-weight:600;color:var(--ink)">Preview only: the form appears embedded here on the live website.</p>
        <p style="margin:0 0 18px">Preview pages can't show embedded forms, so use the button to try it.</p>
        <a href="{form_url}" class="btn btn--lg" target="_blank" rel="noopener noreferrer">Open the consult form</a>
      </div>''', s, flags=re.S)
open(contact, "w", encoding="utf-8").write(s)

files = sorted(os.path.relpath(os.path.join(d, f), dest).replace(os.sep, "/")
               for d, _, fs in os.walk(dest) for f in fs if not (d == dest and f == "index.html"))
print(json.dumps([{"path": p} for p in files]))
