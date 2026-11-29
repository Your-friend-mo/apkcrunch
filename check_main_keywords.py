import os
import re

BASE_DIR = r"c:\Users\m\Documents\apkcrunch"

main_kw_pages = [
    ("index.html", "apkcrunch"),
    ("apkcrunch-co.html", "apkcrunch co"),
    ("apkcrunch-com.html", "apkcrunch com"),
    ("apkcrunch-dot-com.html", "apkcrunch.com"),
    ("apkcrunch.com.html", "apkcrunch.com"),
    ("ouvrecettte-porte-cajun-lyrics.html", "ouvrecettte porte cajun lyrics")
]

for fn, kw in main_kw_pages:
    fp = os.path.join(BASE_DIR, fn)
    with open(fp, "r", encoding="utf-8") as f:
        html = f.read()
    pattern = re.compile(re.escape(kw), re.IGNORECASE)
    matches = pattern.findall(html)
    
    # Check Title
    title = re.search(r"<title>(.*?)</title>", html, re.I)
    title_str = title.group(1) if title else "NONE"
    
    # Check H1
    h1 = re.search(r"<h1[^>]*>(.*?)</h1>", html, re.I | re.DOTALL)
    h1_str = h1.group(1).strip() if h1 else "NONE"
    
    # Check H2s
    h2s = re.findall(r"<h2[^>]*>(.*?)</h2>", html, re.I | re.DOTALL)
    
    print(f"=== {fn} (Target Keyword: '{kw}') ===")
    print(f"Total count in HTML: {len(matches)}")
    print(f"Title: {title_str} (Has KW: {bool(pattern.search(title_str))})")
    print(f"H1: {h1_str} (Has KW: {bool(pattern.search(h1_str))})")
    print(f"H2 count: {len(h2s)}, H2s with KW: {sum(1 for h in h2s if pattern.search(h))}")
    print()
