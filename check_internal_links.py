import os
import re

base = r"c:\Users\m\Documents\apkcrunch"
html_files = [f for f in os.listdir(base) if f.endswith(".html")]

broken_links = []
total_links = 0

for fn in html_files:
    fp = os.path.join(base, fn)
    with open(fp, "r", encoding="utf-8") as f:
        html = f.read()
    hrefs = re.findall(r'href=["\']([^"\']+)["\']', html)
    for href in hrefs:
        total_links += 1
        if href.startswith(('http://', 'https://', 'mailto:', 'tel:', '#', 'javascript:')):
            continue
        clean_target = href.split('?')[0].split('#')[0]
        if not clean_target:
            continue
        target_path = os.path.join(base, clean_target)
        if not os.path.exists(target_path):
            broken_links.append(f"{fn} -> {href} (Target not found: {clean_target})")

print(f"Audited {total_links} total links across {len(html_files)} HTML pages.")
if broken_links:
    print(f"FAIL: Found {len(broken_links)} broken internal links:")
    for b in broken_links:
        print(" [!] " + b)
else:
    print("PASS: Zero broken internal links found! All href links resolve cleanly.")
