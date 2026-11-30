import os
import re
import html as html_mod

BASE_DIR = r"c:\Users\m\Documents\apkcrunch"
fp = os.path.join(BASE_DIR, "index.html")

with open(fp, "r", encoding="utf-8") as f:
    raw_html = f.read()

unescaped_html = html_mod.unescape(raw_html)

# Clean word count
no_scripts = re.sub(r"<(script|style)[^>]*>.*?</\1>", " ", raw_html, flags=re.DOTALL | re.IGNORECASE)
no_comments = re.sub(r"<!--.*?-->", " ", no_scripts, flags=re.DOTALL)
text_only = re.sub(r"<[^>]+>", " ", no_comments)
words = len(re.findall(r"\b[A-Za-z0-9\._-]+\b", text_only))

# 1. Main Keyword: Standalone 'apkcrunch' (not followed by co, com, or .com)
p_main_standalone = re.compile(r'\bapkcrunch\b(?!\s+(?:co|com)\b)(?!\.com\b)', re.IGNORECASE)
p_co = re.compile(r'\bapkcrunch co\b', re.IGNORECASE)
p_com = re.compile(r'\bapkcrunch com\b', re.IGNORECASE)
p_dot_com = re.compile(r'\bapkcrunch\.com\b', re.IGNORECASE)
p_lyrics = re.compile(r'\bouvrecettte porte cajun lyrics\b', re.IGNORECASE)

kws = [
    ("apkcrunch (Main Brand KW)", p_main_standalone, 15, 15),
    ("apkcrunch co", p_co, 11, 12),
    ("apkcrunch com", p_com, 11, 12),
    ("apkcrunch.com", p_dot_com, 11, 12),
    ("ouvrecettte porte cajun lyrics", p_lyrics, 11, 12),
]

print("================================================================")
print("  INDEX.HTML CONSOLIDATED KEYWORDS AUDIT")
print("================================================================")
print(f"Total Text Words: {words}")
print()

# Check Title
title_m = re.search(r"<title>(.*?)</title>", raw_html, re.I)
title_str = title_m.group(1) if title_m else "NONE"
print(f"Title: {title_str}")

# Check Meta Description
desc_m = re.search(r'<meta\s+name=["\']description["\']\s+content=["\']([^"\']*)["\']', raw_html, re.I)
desc_str = desc_m.group(1) if desc_m else "NONE"
print(f"Meta Description ({len(desc_str)} chars): {desc_str}")

# Check H1
h1_m = re.search(r"<h1[^>]*>(.*?)</h1>", raw_html, re.I | re.DOTALL)
h1_str = h1_m.group(1).strip() if h1_m else "NONE"
print(f"H1: {h1_str}")

# Check Spotlight Phrase
spot_m = re.search(r'class="seo-spotlight-phrase">(.*?)</p>', raw_html, re.I | re.DOTALL)
spot_str = spot_m.group(1).strip() if spot_m else "NONE"
print(f"Spotlight Phrase: {spot_str}")
print()

all_pass = True
for name, pat, min_c, max_c in kws:
    matches = pat.findall(unescaped_html)
    cnt = len(matches)
    status = "PASS" if min_c <= cnt <= max_c else "FAIL"
    if status == "FAIL":
        all_pass = False
    density = (cnt / words) * 100.0
    print(f"[{status}] {name:30} -> Found: {cnt:2d} (Expected: {min_c}-{max_c}) | Density: {density:.2f}%")

# Cumulative mentions of 'apkcrunch' as a substring across the entire page
cum_matches = re.findall(r'apkcrunch', unescaped_html, re.I)
print(f"\n[INFO] Total cumulative mentions of word 'apkcrunch' across page: {len(cum_matches)}")

print("\n" + ("ALL KEYWORDS VERIFIED SUCCESSFULLY!" if all_pass else "FAILURES DETECTED!"))
