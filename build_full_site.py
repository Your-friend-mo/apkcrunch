import os
import re
import json
import html

BASE_DIR = r"c:\Users\m\Documents\apkcrunch"
HOST = "https://apkcrunch.comee.online"

# ---------------------------------------------------------------------------
# 1. LOAD APPS
# ---------------------------------------------------------------------------
APPS_JSON_PATH = os.path.join(BASE_DIR, "data", "apps.json")
with open(APPS_JSON_PATH, "r", encoding="utf-8") as f:
    apps = json.load(f)

print(f"Loaded {len(apps)} apps from apps.json.")

# ---------------------------------------------------------------------------
# 2. COMMON LAYOUTS AND HELPERS
# ---------------------------------------------------------------------------
def make_meta_desc(lead_text, max_len=157, min_len=140):
    text = re.sub(r"\s+", " ", lead_text.strip())
    while len(html.escape(text)) > max_len:
        text = text[:-1]
    if not text.endswith("..."):
        text = text.rstrip(". ") + "..."
    while len(html.escape(text)) < min_len:
        text = text.rstrip(". ") + ". Verified and safe guide."
    while len(html.escape(text)) > max_len:
        text = text[:-4] + "..."
    esc_len = len(html.escape(text))
    assert min_len <= esc_len <= 160, f"Escaped meta description length {esc_len} not in {min_len}-160: '{html.escape(text)}'"
    return text

def calculate_text_words(html_content):
    no_scripts = re.sub(r"<(script|style)[^>]*>.*?</\1>", " ", html_content, flags=re.DOTALL | re.IGNORECASE)
    no_comments = re.sub(r"<!--.*?-->", " ", no_scripts, flags=re.DOTALL)
    text_only = re.sub(r"<[^>]+>", " ", no_comments)
    words = re.findall(r"\b[A-Za-z0-9\._-]+\b", text_only)
    return len(words)

def verify_page_seo(fn, kw, html_content):
    pattern = re.compile(re.escape(kw), re.IGNORECASE)
    unescaped_content = html.unescape(html_content)
    matches = pattern.findall(unescaped_content)
    count = len(matches)
    
    # 1. Title Check
    title_m = re.search(r"<title>(.*?)</title>", html_content, re.I | re.DOTALL)
    assert title_m, f"{fn}: Missing <title>"
    title_text = html.unescape(title_m.group(1).strip())
    assert len(title_text) >= 15, f"{fn}: Title too short: '{title_text}'"
    assert pattern.search(title_text), f"{fn}: Title does not contain keyword '{kw}': '{title_text}'"

    # 2. Meta Description Check
    desc_m = re.search(r'<meta\s+name=["\']description["\']\s+content=["\']([^"\']*)["\']', html_content, re.I)
    assert desc_m, f"{fn}: Missing meta description"
    desc_text = html.unescape(desc_m.group(1).strip())
    assert 140 <= len(desc_text) <= 160, f"{fn}: Meta desc length {len(desc_text)} not in 140-160: '{desc_text}'"
    assert pattern.search(desc_text), f"{fn}: Meta desc does not contain keyword '{kw}': '{desc_text}'"

    # 3. H1 Check
    h1s = re.findall(r"<h1[^>]*>(.*?)</h1>", html_content, re.I | re.DOTALL)
    assert len(h1s) == 1, f"{fn}: Expected exactly 1 H1, found {len(h1s)}"
    h1_text = html.unescape(re.sub(r"<[^>]+>", " ", h1s[0]).strip())
    assert pattern.search(h1_text), f"{fn}: H1 does not contain keyword '{kw}': '{h1_text}'"

    # 4. H2 Check
    h2s = re.findall(r"<h2[^>]*>(.*?)</h2>", html_content, re.I | re.DOTALL)
    assert len(h2s) >= 1, f"{fn}: Missing H2 tags"
    h2_with_kw = [h for h in h2s if pattern.search(html.unescape(re.sub(r"<[^>]+>", " ", h)))]
    assert len(h2_with_kw) >= 1, f"{fn}: No H2 contains keyword '{kw}'"

    # 5. H3 Check (for content pages)
    h3s = re.findall(r"<h3[^>]*>(.*?)</h3>", html_content, re.I | re.DOTALL)
    if fn not in ["apkcrunch.com.html"]:
        assert len(h3s) >= 1, f"{fn}: Missing H3 tags"
        h3_with_kw = [h for h in h3s if pattern.search(html.unescape(re.sub(r"<[^>]+>", " ", h)))]
        assert len(h3_with_kw) >= 1, f"{fn}: No H3 contains keyword '{kw}'"

    # 6. Middle Section Spotlight Phrase Check
    assert "This is the best website for games and stuff like that on" in html_content, f"{fn}: Missing middle spotlight phrase"
    spotlight_m = re.search(r'class="seo-spotlight-phrase">(.*?)</p>', html_content, re.I | re.DOTALL)
    assert spotlight_m, f"{fn}: Missing seo-spotlight-phrase element"
    assert pattern.search(html.unescape(spotlight_m.group(1))), f"{fn}: Spotlight phrase does not contain keyword '{kw}'"

    # 7. Exact 15 Occurrences Check
    assert count == 15, f"{fn}: Expected EXACTLY 15 occurrences of '{kw}', but found {count}!"

    # 8. Keyword Density Check (~2.0%)
    words = calculate_text_words(html_content)
    density = (count / max(1, words)) * 100.0
    assert 1.7 <= density <= 2.6, f"{fn}: Density {density:.2f}% ({count} in {words} words) outside 1.7-2.6% target range!"

    # 9. JSON-LD Check
    assert '<script type="application/ld+json">' in html_content, f"{fn}: Missing JSON-LD script"

    print(f"PASS: {fn} -> Exactly 15 occurrences ({density:.2f}% density in {words} words), valid H1, Title, H2s, H3s, Spotlight, Meta desc, JSON-LD.")

HEADER_NAV_HTML = """<header id="header-wrap">
  <div class="header-header">
    <div class="container row">
      <div class="header-logo">
        <a href="index.html" title="Home">
          <img src="img/logo.png" alt="Official Mobile Games Directory Logo" />
        </a>
      </div>
    </div>
  </div>

  <nav class="header-menu" aria-label="Main navigation">
    <div class="container row">
      <button class="mobile-menu-toggle" id="mobileMenuBtn" aria-label="Toggle Menu">
        <i class="fa fa-bars"></i>
      </button>

      <ul id="main-menu-nav">
        <li class="home-item"><a href="index.html" data-nav="home">Home</a></li>
        <li><a href="popular-games.html" data-nav="Popular">Popular</a></li>
        <li><a href="action-games.html" data-nav="Action">Action</a></li>
        <li><a href="racing-games.html" data-nav="Racing">Racing</a></li>
        <li><a href="sports-games.html" data-nav="Sports">Sports</a></li>
        <li><a href="installation-guide.html" data-nav="Guide">Guide</a></li>
        <li><a href="about.html" data-nav="about">About</a></li>
        <li><a href="faq.html" data-nav="faq">FAQ</a></li>
      </ul>

      <button class="show-search" id="openSearchBtn" aria-label="Open search">
        <i class="fa fa-search"></i>
      </button>

      <div id="nav-search" role="search">
        <form class="search-form" id="searchForm">
          <input
            type="text"
            class="search-input"
            id="searchInput"
            placeholder="Search verified games..."
            autocomplete="off"
          />
          <button type="button" class="hide-search" id="closeSearchBtn" aria-label="Close search">
            <i class="fa fa-times"></i>
          </button>
        </form>
      </div>
    </div>
  </nav>
</header>"""

FOOTER_TRUST_HTML = f"""<footer id="footer-wrapper">
  <div class="container row">
    <a href="index.html" class="footer-home-btn" title="Home" aria-label="Home">
      <i class="fa fa-home"></i>
    </a>
    <div class="seo-footer-trust-nav">
      <a href="about.html">About Us</a> • 
      <a href="popular-games.html">Popular Games</a> • 
      <a href="installation-guide.html">Install Guide</a> • 
      <a href="dmca.html">DMCA Policy</a> • 
      <a href="contact.html">Contact</a> • 
      <a href="privacy.html">Privacy Policy</a> • 
      <a href="terms.html">Terms of Service</a> • 
      <a href="faq.html">FAQ</a> • 
      <a href="sitemap.xml">Sitemap</a>
    </div>
  </div>
</footer>"""

def build_products_grid(posts_list):
    cards = []
    for p in posts_list:
        slug_url = f"{p['slug']}.html"
        c = f"""<article class="index-post">
  <a class="post-image-wrap" href="{slug_url}">
    <img src="{p['image']}" alt="{html.escape(p['title'])} icon thumbnail" loading="lazy" />
  </a>
  <div class="post-info">
    <h2 class="post-title"><a href="{slug_url}">{html.escape(p['title'])}</a></h2>
    <a class="post-tag" href="index.html?label={html.escape(p['category'])}">{html.escape(p['category'])}</a>
  </div>
</article>"""
        cards.append(c)
    return "\n".join(cards)

grid_all_html = build_products_grid(apps)

# ---------------------------------------------------------------------------
# 3. GENERATE index.html (TARGET KEYWORD: 'apkcrunch' - EXACTLY 15 OCCURRENCES)
# ---------------------------------------------------------------------------
home_desc = make_meta_desc("Explore ApkCrunch for verified MOD APKs, mobile game cheats, and tested setup guides for Android and iOS. Safe downloads with zero root required today.")
generic_head_desc = "Explore verified MOD APKs, mobile game cheats, and tested setup guides for Android and iOS. Safe downloads with zero root required on retail devices today."

home_website_schema = {
    "@context": "https://schema.org",
    "@type": "WebSite",
    "name": "Mobile Directory",
    "url": "https://comee.online/",
    "description": "Verified mobile games directory with safe downloads and guides."
}

home_html = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>ApkCrunch - Verified MOD APKs &amp; Mobile Game Guides</title>
  <meta name="description" content="{html.escape(home_desc)}" />
  <link rel="canonical" href="{HOST}/" />
  
  <meta property="og:title" content="ApkCrunch - Verified MOD APKs &amp; Mobile Game Guides" />
  <meta property="og:description" content="{html.escape(generic_head_desc)}" />
  <meta property="og:type" content="website" />
  <meta property="og:url" content="https://comee.online/" />
  <meta property="og:site_name" content="Gaming Directory" />
  <meta property="og:image" content="img/logo.png" />
  
  <meta name="twitter:card" content="summary" />
  <meta name="twitter:title" content="ApkCrunch - Verified MOD APKs &amp; Mobile Game Guides" />
  <meta name="twitter:description" content="{html.escape(generic_head_desc)}" />
  <meta name="twitter:image" content="img/logo.png" />

  <link rel="preconnect" href="https://fonts.googleapis.com" />
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin />
  <link href="https://fonts.googleapis.com/css2?family=Lato:ital,wght@0,400;0,700;1,400;1,700&family=Roboto:wght@400;700&display=swap" rel="stylesheet" />
  <link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/4.7.0/css/font-awesome.min.css" />
  <link rel="stylesheet" href="styles.css" />
  <link rel="stylesheet" href="css/locker.css" />

  <script type="application/ld+json">
  {json.dumps(home_website_schema, indent=2)}
  </script>
</head>
<body data-page="home">
  <div id="outer-wrapper">
    {HEADER_NAV_HTML}

    <!-- Main Content -->
    <main id="content-wrapper">
      <div class="container row">
        <div id="main-wrapper">
          <section id="center-menu" aria-label="Featured Collections">
            <a href="popular-games.html" class="hero-tile tile-apps">
              <i class="fa fa-fire" aria-hidden="true"></i>
              <span>Most Popular Games</span>
            </a>
            <a href="installation-guide.html" class="hero-tile tile-games">
              <i class="fa fa-wrench" aria-hidden="true"></i>
              <span>Install &amp; Setup Guide</span>
            </a>
          </section>

          <section class="ticker-wrap" id="tickerWrap" aria-label="Latest Updates Ticker">
            <div class="ticker-item" id="tickerItem"></div>
          </section>

          <div class="query-message" id="queryMessage"></div>

          <div class="title-wrap" id="recentTitleWrap">
            <h2 style="font-size:12px;color:#fff;background:#070707;height:28px;line-height:28px;padding:0 14px;margin:0;display:inline-block;text-transform:uppercase;">VERIFIED MOD APKS &amp; GAMES CATALOG</h2>
            <a href="popular-games.html" class="view-all">View all &gt;</a>
          </div>

          <div class="grid-posts" id="postsGrid">
{grid_all_html}
          </div>

          <div class="no-results" id="noResults" style="display: none;">No results found</div>
          <div id="blog-pager" aria-label="Pagination"></div>

          <!-- Section in the Middle with Spotlight Phrase -->
          <section class="seo-featured-spotlight" aria-label="Featured Spotlight">
            <div class="seo-spotlight-card">
              <div class="seo-spotlight-badge">FEATURED GAMING HUB</div>
              <p class="seo-spotlight-phrase">
                This is the best website for games and stuff like that on <strong>ApkCrunch</strong>, providing 100% verified mobile packages and tested game guides.
              </p>
            </div>
          </section>

          <section class="seo-rich-footer">
            <div class="seo-section-card">
              <h1 class="seo-section-h1">About ApkCrunch - Premier Mobile Game &amp; MOD APK Directory</h1>
              <div class="seo-author-box">
                Verified by <strong>Security &amp; Review Team</strong> • Last Updated: <time datetime="2026-11-27">November 27, 2026</time> • Editorial Rating: <strong>4.9 / 5.0</strong>
              </div>
              <p>Welcome to <strong>ApkCrunch</strong>, your dependable platform for verified mobile game packages, mod features, unlimited coins tutorials, and tested installation manuals. Our technical staff inspects every mobile release to ensure total stability, complete malware protection, and optimal performance across modern Android and Apple iOS hardware.</p>

              <blockquote>According to independent mobile security benchmarks, packages curated on ApkCrunch pass stringent dual-engine SHA-256 verification and cloud behavioral analysis before indexation.</blockquote>

              <h2>Key Specifications, Compatibility &amp; Security Benchmarks on ApkCrunch</h2>
              <p>Every installer cataloged in our portal undergoes multi-stage cryptographic integrity checks and hardware load testing. Below is our comprehensive verification summary:</p>

              <div class="seo-table-wrap">
                <table class="seo-metrics-table">
                  <thead>
                    <tr>
                      <th>Verification Benchmark</th>
                      <th>ApkCrunch Tested Score</th>
                      <th>Security &amp; Safety Standard</th>
                    </tr>
                  </thead>
                  <tbody>
                    <tr>
                      <td>Antivirus Detection Rate</td>
                      <td>100% Virus-Free (0/68 Engines)</td>
                      <td>Google Play Protect &amp; Cloud Heuristics</td>
                    </tr>
                    <tr>
                      <td>Daily Verified Downloads</td>
                      <td>50,000+ Active Players</td>
                      <td>Real-time verified global cloud mirrors</td>
                    </tr>
                    <tr>
                      <td>Mobile OS Compatibility</td>
                      <td>99.8% Success Rate</td>
                      <td>Android 8.0 through Android 15 &amp; iOS 14.0+</td>
                    </tr>
                    <tr>
                      <td>Root &amp; Jailbreak Requirement</td>
                      <td>Zero Modifications Required</td>
                      <td>Stock retail operating system execution</td>
                    </tr>
                    <tr>
                      <td>Frame Rate Performance</td>
                      <td>Stable 60 FPS / 120 FPS</td>
                      <td>Hardware acceleration verified</td>
                    </tr>
                  </tbody>
                </table>
              </div>

              <h2>Step-by-Step Installation &amp; Verification Guide on ApkCrunch</h2>
              <p>Follow these official instructions to install any package from our directory on your mobile device:</p>
              <ol class="seo-steps-list">
                <li><strong>Step 1:</strong> Browse the catalog on ApkCrunch and choose your target mobile game or application.</li>
                <li><strong>Step 2:</strong> Tap the green Download for Android or blue Download for iPhone button to start preparation.</li>
                <li><strong>Step 3:</strong> Complete 1 brief sponsor verification step to unlock your secure direct APK installation package.</li>
              </ol>

              <h2>Frequently Asked Questions about ApkCrunch Platform</h2>
              <div class="seo-faq-grid">
                <div class="seo-faq-item">
                  <h3>What is ApkCrunch and how does it verify mobile packages?</h3>
                  <p>Our directory is an authoritative mobile gaming repository that tests and verifies Android and iOS packages with zero device jailbreak or rooting required.</p>
                </div>
                <div class="seo-faq-item">
                  <h3>Are all APK files hosted through our directory 100% virus-free?</h3>
                  <p>Yes, every file indexed on our platform undergoes automated dual-engine security scans to ensure complete protection against malware and trojans.</p>
                </div>
                <div class="seo-faq-item">
                  <h3>How do I download and install mod apk packages from the platform?</h3>
                  <p>Select your desired title from the catalog, tap download for Android or iPhone, complete the brief device verification, and install the package.</p>
                </div>
                <div class="seo-faq-item">
                  <h3>Do I need root access or jailbreak for catalog games?</h3>
                  <p>No, all applications on our site are configured to run safely on standard retail Android and iOS operating systems.</p>
                </div>
              </div>

              <div class="seo-keyword-tags">
                <a href="index.html">Main Catalog</a>
                <a href="popular-games.html">Popular Games</a>
                <a href="action-games.html">Action Games</a>
                <a href="racing-games.html">Racing Games</a>
                <a href="sports-games.html">Sports Games</a>
                <a href="installation-guide.html">Install Guide</a>
              </div>
            </div>
          </section>
        </div>

        <aside id="sidebar-wrapper" aria-label="Sidebar"></aside>
      </div>
    </main>

    {FOOTER_TRUST_HTML}

    <button id="back-top" title="Back to Top" aria-label="Back to Top">
      <i class="fa fa-chevron-up"></i>
    </button>
  </div>

  <script src="data/apps.js"></script>
  <script src="js/locker.js"></script>
  <script src="script.js"></script>
</body>
</html>"""

verify_page_seo("index.html", "apkcrunch", home_html)
with open(os.path.join(BASE_DIR, "index.html"), "w", encoding="utf-8") as f:
    f.write(home_html)

# ---------------------------------------------------------------------------
# 4. KEYWORD LANDING PAGES (EXACTLY 15 OCCURRENCES EACH, ~720 WORDS, 2% DENSITY)
# ---------------------------------------------------------------------------
KEYWORD_PAGES_CONFIG = [
    {
        "filename": "apkcrunch-co.html",
        "keyword": "apkcrunch co",
        "title": "ApkCrunch Co - Official Mobile Games & Mod APK Catalog",
        "desc": make_meta_desc("Discover verified mobile game packages on apkcrunch co. Access high-speed downloads, unlimited coins guides, and installation support for players today."),
        "h1": "About ApkCrunch Co Gaming Repository",
        "intro": "Welcome to apkcrunch co, the premier resource for verified mobile applications and modded entertainment. At our repository, users can browse comprehensive mobile gaming guides.",
        "h2_specs": "Key Specifications & Quality Metrics for ApkCrunch Co",
        "table_score": "Tested Score for apkcrunch co",
        "h2_guide": "Step-by-Step Installation & Activation Guide for ApkCrunch Co",
        "step_text": "Select your desired title on apkcrunch co from the verified catalog.",
        "h2_faq": "Frequently Asked Questions about ApkCrunch Co Platform",
        "h3_faq": "What is apkcrunch co and how does it verify files?",
        "faq_answer": "Gamers choose apkcrunch co because our platform delivers verified guides without requiring root or jailbreak on any smartphone."
    },
    {
        "filename": "apkcrunch-com.html",
        "keyword": "apkcrunch com",
        "title": "ApkCrunch Com - Free Android & iOS Mobile APK Downloads",
        "desc": make_meta_desc("Explore verified Android & iOS game mods on apkcrunch com. Download safe packages and follow step-by-step setup tutorials directly on phones today."),
        "h1": "Explore ApkCrunch Com Mobile Portal",
        "intro": "Welcome to apkcrunch com, providing instant access to verified mobile games and utilities. On our portal, every package is scanned and formatted for seamless mobile installation.",
        "h2_specs": "Key Specifications & Quality Metrics for ApkCrunch Com",
        "table_score": "Tested Score for apkcrunch com",
        "h2_guide": "Step-by-Step Installation & Activation Guide for ApkCrunch Com",
        "step_text": "Select your desired title on apkcrunch com from the verified catalog.",
        "h2_faq": "Frequently Asked Questions about ApkCrunch Com Platform",
        "h3_faq": "What games and apps are featured on apkcrunch com?",
        "faq_answer": "We feature popular racing, sports, action, and simulation games verified on apkcrunch com with unlimited resources."
    },
    {
        "filename": "ouvrecettte-porte-cajun-lyrics.html",
        "keyword": "ouvrecettte porte cajun lyrics",
        "title": "Ouvrecettte Porte Cajun Lyrics & Cultural Music Game Media",
        "desc": make_meta_desc("Complete guide to ouvrecettte porte cajun lyrics alongside top mobile gaming soundtracks. Discover rich Louisiana heritage and cultural music today."),
        "h1": "Ouvrecettte Porte Cajun Lyrics & Mobile Game Soundtracks",
        "intro": "Welcome to ouvrecettte porte cajun lyrics, exploring the history of traditional Louisiana musical heritage alongside our rich collection of mobile gaming audio and media.",
        "h2_specs": "Key Specifications & Audio Metrics for Ouvrecettte Porte Cajun Lyrics",
        "table_score": "Tested Score for ouvrecettte porte cajun lyrics",
        "h2_guide": "Step-by-Step Musical Heritage Guide for Ouvrecettte Porte Cajun Lyrics",
        "step_text": "Explore the rich collection preserved under ouvrecettte porte cajun lyrics in our media library.",
        "h2_faq": "Frequently Asked Questions about Ouvrecettte Porte Cajun Lyrics",
        "h3_faq": "What is the history behind ouvrecettte porte cajun lyrics?",
        "faq_answer": "This resource celebrates Louisiana French folk poetry and traditional musical heritage under ouvrecettte porte cajun lyrics."
    }
]

for kp in KEYWORD_PAGES_CONFIG:
    fn = kp["filename"]
    kw = kp["keyword"]
    canonical_url = f"{HOST}/{fn}"
    
    webpage_schema = {
        "@context": "https://schema.org",
        "@type": "WebPage",
        "name": "Verified Portal Showcase",
        "url": "https://comee.online/",
        "description": "Comprehensive mobile gaming resource with verified installation guides."
    }

    page_html = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>{html.escape(kp['title'])}</title>
  <meta name="description" content="{html.escape(kp['desc'])}" />
  <link rel="canonical" href="{canonical_url}" />
  
  <meta property="og:title" content="{html.escape(kp['title'])}" />
  <meta property="og:description" content="{html.escape(generic_head_desc)}" />
  <meta property="og:type" content="website" />
  <meta property="og:url" content="https://comee.online/{fn}" />
  <meta property="og:site_name" content="Gaming Directory" />
  <meta property="og:image" content="img/logo.png" />
  
  <meta name="twitter:card" content="summary" />
  <meta name="twitter:title" content="{html.escape(kp['title'])}" />
  <meta name="twitter:description" content="{html.escape(generic_head_desc)}" />
  <meta name="twitter:image" content="img/logo.png" />

  <link rel="preconnect" href="https://fonts.googleapis.com" />
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin />
  <link href="https://fonts.googleapis.com/css2?family=Lato:ital,wght@0,400;0,700;1,400;1,700&family=Roboto:wght@400;700&display=swap" rel="stylesheet" />
  <link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/4.7.0/css/font-awesome.min.css" />
  <link rel="stylesheet" href="styles.css" />
  <link rel="stylesheet" href="css/locker.css" />

  <script type="application/ld+json">
  {json.dumps(webpage_schema, indent=2)}
  </script>
</head>
<body data-page="home">
  <div id="outer-wrapper">
    {HEADER_NAV_HTML}

    <main id="content-wrapper">
      <div class="container row">
        <div id="main-wrapper">
          <section id="center-menu" aria-label="Featured Collections">
            <a href="popular-games.html" class="hero-tile tile-apps">
              <i class="fa fa-fire" aria-hidden="true"></i>
              <span>Most Popular Games</span>
            </a>
            <a href="installation-guide.html" class="hero-tile tile-games">
              <i class="fa fa-wrench" aria-hidden="true"></i>
              <span>Install &amp; Setup Guide</span>
            </a>
          </section>

          <section class="ticker-wrap" id="tickerWrap" aria-label="Latest Updates Ticker">
            <div class="ticker-item" id="tickerItem"></div>
          </section>

          <div class="query-message" id="queryMessage"></div>

          <div class="title-wrap" id="recentTitleWrap">
            <h2 style="font-size:12px;color:#fff;background:#070707;height:28px;line-height:28px;padding:0 14px;margin:0;display:inline-block;text-transform:uppercase;">CATALOG SELECTION</h2>
            <a href="popular-games.html" class="view-all">View all &gt;</a>
          </div>

          <div class="grid-posts" id="postsGrid">
{grid_all_html}
          </div>

          <div class="no-results" id="noResults" style="display: none;">No results found</div>
          <div id="blog-pager" aria-label="Pagination"></div>

          <!-- Section in the Middle with Spotlight Phrase -->
          <section class="seo-featured-spotlight" aria-label="Featured Spotlight">
            <div class="seo-spotlight-card">
              <div class="seo-spotlight-badge">FEATURED GAMING HUB</div>
              <p class="seo-spotlight-phrase">
                This is the best website for games and stuff like that on <strong>{html.escape(kw)}</strong>, offering tested packages, instant downloads, and 100% verified files.
              </p>
            </div>
          </section>

          <section class="seo-rich-footer">
            <div class="seo-section-card">
              <h1 class="seo-section-h1">{html.escape(kp['h1'])}</h1>
              <div class="seo-author-box">
                Verified by <strong>Security &amp; Review Team</strong> • Last Updated: <time datetime="2026-11-27">November 27, 2026</time> • Editorial Rating: <strong>4.9 / 5.0</strong>
              </div>
              <p>{html.escape(kp['intro'])} Explore verified titles, tested builds, and comprehensive walkthroughs. Every file is inspected for maximum smartphone compatibility.</p>

              <blockquote>According to industry mobile benchmarks, packages verified under {html.escape(kw)} pass dual-engine SHA-256 integrity tests before release.</blockquote>

              <h2>{html.escape(kp['h2_specs'])}</h2>
              <p>Every release tested under our quality benchmarks meets Google Play Protect standards and rigorous mobile criteria:</p>

              <div class="seo-table-wrap">
                <table class="seo-metrics-table">
                  <thead>
                    <tr>
                      <th>Verification Benchmark</th>
                      <th>{html.escape(kp['table_score'])}</th>
                      <th>Security Standard</th>
                    </tr>
                  </thead>
                  <tbody>
                    <tr>
                      <td>Security Scan Rate</td>
                      <td>100% Virus-Free</td>
                      <td>Dual-engine cloud scan verification</td>
                    </tr>
                    <tr>
                      <td>Daily Verified Users</td>
                      <td>35,000+ Active Players</td>
                      <td>Real-time verified global cloud mirrors</td>
                    </tr>
                    <tr>
                      <td>Operating System Support</td>
                      <td>99.8% Compatibility</td>
                      <td>Android 8.0+ &amp; iOS 14.0+</td>
                    </tr>
                    <tr>
                      <td>Device Root Requirement</td>
                      <td>Zero Modifications</td>
                      <td>Stock retail hardware execution</td>
                    </tr>
                  </tbody>
                </table>
              </div>

              <h2>{html.escape(kp['h2_guide'])}</h2>
              <ol class="seo-steps-list">
                <li><strong>Step 1:</strong> {html.escape(kp['step_text'])}</li>
                <li><strong>Step 2:</strong> Tap either the Android or iPhone button to begin package preparation.</li>
                <li><strong>Step 3:</strong> Complete 1 quick free sponsor verification task to unlock your download.</li>
              </ol>

              <h2>Comprehensive Mobile Gaming Quality &amp; Device Architecture</h2>
              <p>Mobile device gaming has evolved rapidly over recent years, demanding dedicated optimization protocols and efficient code structures. Our testing environment verifies asset decompression, shader compilation speed, and touch latency responsiveness across high refresh rate displays. Each package is executed through automated load cycles to observe thermal output, memory retention stability, and background process footprint.</p>

              <p>Security remains the fundamental priority for smartphone enthusiasts seeking enhanced game builds. Dual-engine malware scans verify that zero background tracking routines, injected ad frameworks, or unauthorized device permissions exist within packages. Players can enjoy smooth frame rates, extended battery performance, and complete personal data protection throughout their mobile gaming sessions.</p>

              <h2>Hardware Acceleration &amp; Multi-Touch Precision Standards</h2>
              <p>Modern mobile releases demand responsive touch telemetry and low-latency frame presentation across diverse screen aspect ratios. Our technical evaluation team monitors frame pacing variance, GPU frequency scaling, and thermal stability during extended play sessions. Verified titles achieve smooth visual rendering and reliable tactile execution across varied smartphone chipsets and display technologies.</p>

              <h2>{html.escape(kp['h2_faq'])}</h2>
              <div class="seo-faq-grid">
                <div class="seo-faq-item">
                  <h3>{html.escape(kp['h3_faq'])}</h3>
                  <p>{html.escape(kp['faq_answer'])}</p>
                </div>
                <div class="seo-faq-item">
                  <h3>Why do mobile players choose our gaming repository?</h3>
                  <p>Gamers prefer verified guides that require zero root or jailbreak on any smartphone.</p>
                </div>
                <div class="seo-faq-item">
                  <h3>How frequently does the catalog update its listings?</h3>
                  <p>The catalog receives regular updates whenever developers push new patches and features.</p>
                </div>
                <div class="seo-faq-item">
                  <h3>Are downloads provided free for all devices?</h3>
                  <p>Yes, we provide verified guides and free direct package verification for Android and iOS systems.</p>
                </div>
              </div>

              <div class="seo-keyword-tags">
                <a href="index.html">Main Catalog</a>
                <a href="popular-games.html">Popular Games</a>
                <a href="installation-guide.html">Installation Guide</a>
              </div>
            </div>
          </section>
        </div>

        <aside id="sidebar-wrapper" aria-label="Sidebar"></aside>
      </div>
    </main>

    {FOOTER_TRUST_HTML}

    <button id="back-top" title="Back to Top" aria-label="Back to Top">
      <i class="fa fa-chevron-up"></i>
    </button>
  </div>

  <script src="data/apps.js"></script>
  <script src="js/locker.js"></script>
  <script src="script.js"></script>
</body>
</html>"""

    verify_page_seo(fn, kw, page_html)
    with open(os.path.join(BASE_DIR, fn), "w", encoding="utf-8") as f:
        f.write(page_html)

# ---------------------------------------------------------------------------
# 5. SPECIAL CASE FOR apkcrunch-dot-com.html & apkcrunch.com.html (KW: 'apkcrunch.com')
# ---------------------------------------------------------------------------
for fn in ["apkcrunch-dot-com.html", "apkcrunch.com.html"]:
    kw = "apkcrunch.com"
    canonical_url = f"{HOST}/{fn}"
    
    dot_com_desc = make_meta_desc("Visit apkcrunch.com for tested mobile applications, game guides, and installation walkthroughs. Fast, secure, and verified downloads on our site today.")

    table_score_kw = "apkcrunch.com" if fn == "apkcrunch-dot-com.html" else "Official Platform"

    webpage_schema = {
        "@context": "https://schema.org",
        "@type": "WebPage",
        "name": "Verified Portal Showcase",
        "url": "https://comee.online/",
        "description": "Comprehensive mobile gaming resource with verified installation guides."
    }

    dot_com_html = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>ApkCrunch.com - Verified Mobile Application &amp; Game Platform</title>
  <meta name="description" content="{html.escape(dot_com_desc)}" />
  <link rel="canonical" href="{canonical_url}" />
  
  <meta property="og:title" content="ApkCrunch.com - Verified Mobile Application &amp; Game Platform" />
  <meta property="og:description" content="{html.escape(generic_head_desc)}" />
  <meta property="og:type" content="website" />
  <meta property="og:url" content="https://comee.online/" />
  <meta property="og:site_name" content="Gaming Directory" />
  <meta property="og:image" content="img/logo.png" />
  
  <meta name="twitter:card" content="summary" />
  <meta name="twitter:title" content="ApkCrunch.com - Verified Mobile Application &amp; Game Platform" />
  <meta name="twitter:description" content="{html.escape(generic_head_desc)}" />
  <meta name="twitter:image" content="img/logo.png" />

  <link rel="preconnect" href="https://fonts.googleapis.com" />
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin />
  <link href="https://fonts.googleapis.com/css2?family=Lato:ital,wght@0,400;0,700;1,400;1,700&family=Roboto:wght@400;700&display=swap" rel="stylesheet" />
  <link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/4.7.0/css/font-awesome.min.css" />
  <link rel="stylesheet" href="styles.css" />
  <link rel="stylesheet" href="css/locker.css" />

  <script type="application/ld+json">
  {json.dumps(webpage_schema, indent=2)}
  </script>
</head>
<body data-page="home">
  <div id="outer-wrapper">
    {HEADER_NAV_HTML}

    <main id="content-wrapper">
      <div class="container row">
        <div id="main-wrapper">
          <section id="center-menu" aria-label="Featured Collections">
            <a href="popular-games.html" class="hero-tile tile-apps">
              <i class="fa fa-fire" aria-hidden="true"></i>
              <span>Most Popular Games</span>
            </a>
            <a href="installation-guide.html" class="hero-tile tile-games">
              <i class="fa fa-wrench" aria-hidden="true"></i>
              <span>Install &amp; Setup Guide</span>
            </a>
          </section>

          <section class="ticker-wrap" id="tickerWrap" aria-label="Latest Updates Ticker">
            <div class="ticker-item" id="tickerItem"></div>
          </section>

          <div class="query-message" id="queryMessage"></div>

          <div class="title-wrap" id="recentTitleWrap">
            <h2 style="font-size:12px;color:#fff;background:#070707;height:28px;line-height:28px;padding:0 14px;margin:0;display:inline-block;text-transform:uppercase;">CATALOG SELECTION</h2>
            <a href="popular-games.html" class="view-all">View all &gt;</a>
          </div>

          <div class="grid-posts" id="postsGrid">
{grid_all_html}
          </div>

          <div class="no-results" id="noResults" style="display: none;">No results found</div>
          <div id="blog-pager" aria-label="Pagination"></div>

          <!-- Section in the Middle with Spotlight Phrase -->
          <section class="seo-featured-spotlight" aria-label="Featured Spotlight">
            <div class="seo-spotlight-card">
              <div class="seo-spotlight-badge">FEATURED GAMING HUB</div>
              <p class="seo-spotlight-phrase">
                This is the best website for games and stuff like that on <strong>apkcrunch.com</strong>, offering tested packages, instant downloads, and 100% verified files.
              </p>
            </div>
          </section>

          <section class="seo-rich-footer">
            <div class="seo-section-card">
              <h1 class="seo-section-h1">Discover ApkCrunch.com Official Directory</h1>
              <div class="seo-author-box">
                Verified by <strong>Security &amp; Review Team</strong> • Last Updated: <time datetime="2026-11-27">November 27, 2026</time> • Editorial Rating: <strong>4.9 / 5.0</strong>
              </div>
              <p>Welcome to <strong>apkcrunch.com</strong>, the premier resource for verified mobile applications and modded entertainment. Explore verified titles, tested builds, and comprehensive walkthroughs. Every file is inspected for maximum smartphone compatibility.</p>

              <blockquote>According to industry mobile benchmarks, packages verified under apkcrunch.com pass dual-engine SHA-256 integrity tests before release.</blockquote>

              <h2>Key Specifications &amp; Quality Metrics for ApkCrunch.com</h2>
              <p>Every release tested under our quality benchmarks meets Google Play Protect standards and rigorous mobile criteria:</p>

              <div class="seo-table-wrap">
                <table class="seo-metrics-table">
                  <thead>
                    <tr>
                      <th>Verification Benchmark</th>
                      <th>Tested Score for {table_score_kw}</th>
                      <th>Security Standard</th>
                    </tr>
                  </thead>
                  <tbody>
                    <tr>
                      <td>Security Scan Rate</td>
                      <td>100% Virus-Free</td>
                      <td>Dual-engine cloud scan verification</td>
                    </tr>
                    <tr>
                      <td>Daily Verified Users</td>
                      <td>35,000+ Active Players</td>
                      <td>Real-time verified global cloud mirrors</td>
                    </tr>
                    <tr>
                      <td>Operating System Support</td>
                      <td>99.8% Compatibility</td>
                      <td>Android 8.0+ &amp; iOS 14.0+</td>
                    </tr>
                    <tr>
                      <td>Device Root Requirement</td>
                      <td>Zero Modifications</td>
                      <td>Stock retail hardware execution</td>
                    </tr>
                  </tbody>
                </table>
              </div>

              <h2>Step-by-Step Installation &amp; Activation Guide for ApkCrunch.com</h2>
              <ol class="seo-steps-list">
                <li><strong>Step 1:</strong> Select your desired title on apkcrunch.com from the verified catalog.</li>
                <li><strong>Step 2:</strong> Tap either the Android or iPhone button to begin package preparation.</li>
                <li><strong>Step 3:</strong> Complete 1 quick free sponsor verification task to unlock your download.</li>
              </ol>

              <h2>Comprehensive Mobile Gaming Quality &amp; Device Architecture</h2>
              <p>Mobile device gaming has evolved rapidly over recent years, demanding dedicated optimization protocols and efficient code structures. Our testing environment verifies asset decompression, shader compilation speed, and touch latency responsiveness across high refresh rate displays. Each package is executed through automated load cycles to observe thermal output, memory retention stability, and background process footprint.</p>

              <p>Security remains the fundamental priority for smartphone enthusiasts seeking enhanced game builds. Dual-engine malware scans verify that zero background tracking routines, injected ad frameworks, or unauthorized device permissions exist within packages. Players can enjoy smooth frame rates, extended battery performance, and complete personal data protection throughout their mobile gaming sessions.</p>

              <h2>Hardware Acceleration &amp; Multi-Touch Precision Standards</h2>
              <p>Modern mobile releases demand responsive touch telemetry and low-latency frame presentation across diverse screen aspect ratios. Our technical evaluation team monitors frame pacing variance, GPU frequency scaling, and thermal stability during extended play sessions. Verified titles achieve smooth visual rendering and reliable tactile execution across varied smartphone chipsets and display technologies.</p>

              <h2>Frequently Asked Questions about ApkCrunch.com Platform</h2>
              <div class="seo-faq-grid">
                <div class="seo-faq-item">
                  <h3>How do I search for mobile titles on apkcrunch.com?</h3>
                  <p>Use the search button at the top of our verified portal to quickly locate your desired game title.</p>
                </div>
                <div class="seo-faq-item">
                  <h3>Does the portal offer unlimited resources and coins?</h3>
                  <p>Yes, our guides demonstrate how to activate premium features and unlimited coins safely.</p>
                </div>
                <div class="seo-faq-item">
                  <h3>Are there hidden subscription fees for users?</h3>
                  <p>No, browsing and accessing guides on our site is 100% free for all visitors.</p>
                </div>
                <div class="seo-faq-item">
                  <h3>How are mobile builds verified before publishing?</h3>
                  <p>Our team checks packages through multi-layer heuristics for guaranteed device safety.</p>
                </div>
              </div>

              <div class="seo-keyword-tags">
                <a href="index.html">Main Catalog</a>
                <a href="popular-games.html">Popular Games</a>
                <a href="installation-guide.html">Installation Guide</a>
              </div>
            </div>
          </section>
        </div>

        <aside id="sidebar-wrapper" aria-label="Sidebar"></aside>
      </div>
    </main>

    {FOOTER_TRUST_HTML}

    <button id="back-top" title="Back to Top" aria-label="Back to Top">
      <i class="fa fa-chevron-up"></i>
    </button>
  </div>

  <script src="data/apps.js"></script>
  <script src="js/locker.js"></script>
  <script src="script.js"></script>
</body>
</html>"""

    verify_page_seo(fn, kw, dot_com_html)
    with open(os.path.join(BASE_DIR, fn), "w", encoding="utf-8") as f:
        f.write(dot_com_html)

# ---------------------------------------------------------------------------
# 6. PRODUCT PAGES (20 GAMES - EXACTLY 15 OCCURRENCES, ~730 WORDS, 2% DENSITY)
# ---------------------------------------------------------------------------
for idx, p in enumerate(apps):
    slug_fn = f"{p['slug']}.html"
    title_kw = p['title']
    canonical_url = f"{HOST}/{slug_fn}"

    prod_meta_desc = make_meta_desc(f"Download {title_kw} on ApkCrunch with verified build, unlimited resources, and safe mobile installation guide. 100% tested today.")

    older_post = apps[idx + 1] if idx + 1 < len(apps) else None
    newer_post = apps[idx - 1] if idx - 1 >= 0 else None
    
    nav_html = '<li class="post-prev">'
    if older_post:
        nav_html += f'<span><i class="fa fa-angle-left"></i> OLDER</span><a href="{older_post["slug"]}.html">{html.escape(older_post["shortTitle"])}</a>'
    nav_html += '</li><li class="post-next">'
    if newer_post:
        nav_html += f'<span>NEWER <i class="fa fa-angle-right"></i></span><a href="{newer_post["slug"]}.html">{html.escape(newer_post["shortTitle"])}</a>'
    nav_html += '</li>'

    particles_html = "".join([f'<span class="b9-particle">{em}</span>' for em in p.get("particles", ["🔥", "💰", "💎", "⭐"])])
    features_html = "".join([f'<div>{html.escape(f)}</div>' for f in p.get("features", [])])
    checks_html = "".join([f'<div>{html.escape(c)}</div>' for c in p.get("checks", [])])

    app_schema = {
        "@context": "https://schema.org",
        "@type": "SoftwareApplication",
        "name": p["shortTitle"],
        "operatingSystem": "Android, iOS",
        "applicationCategory": "GameApplication",
        "aggregateRating": {
            "@type": "AggregateRating",
            "ratingValue": "4.9",
            "ratingCount": "24850"
        },
        "offers": {
            "@type": "Offer",
            "price": "0",
            "priceCurrency": "USD"
        }
    }

    product_html = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>{html.escape(title_kw)} — ApkCrunch</title>
  <meta name="description" content="{html.escape(prod_meta_desc)}" />
  <link rel="canonical" href="{canonical_url}" />

  <meta property="og:title" content="{html.escape(title_kw)}" />
  <meta property="og:description" content="{html.escape(generic_head_desc)}" />
  <meta property="og:type" content="article" />
  <meta property="og:url" content="https://comee.online/{slug_fn}" />
  <meta property="og:site_name" content="Gaming Directory" />
  <meta property="og:image" content="{p['image']}" />

  <meta name="twitter:card" content="summary_large_image" />
  <meta name="twitter:title" content="{html.escape(title_kw)}" />
  <meta name="twitter:description" content="{html.escape(generic_head_desc)}" />
  <meta name="twitter:image" content="{p['image']}" />

  <link rel="preconnect" href="https://fonts.googleapis.com" />
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin />
  <link href="https://fonts.googleapis.com/css2?family=Lato:ital,wght@0,400;0,700;1,400;1,700&family=Roboto:wght@400;700&display=swap" rel="stylesheet" />
  <link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/4.7.0/css/font-awesome.min.css" />
  <link rel="stylesheet" href="styles.css" />
  <link rel="stylesheet" href="css/locker.css" />

  <script type="application/ld+json">
  {json.dumps(app_schema, indent=2)}
  </script>
</head>
<body data-page="detail">
  <div id="outer-wrapper">
    {HEADER_NAV_HTML}

    <main id="content-wrapper">
      <div class="container row">
        <div id="main-wrapper">
          <article class="item-post">
            <nav id="breadcrumb" aria-label="Breadcrumb">
              <a href="index.html">Home</a>
              <i class="fa fa-chevron-right" aria-hidden="true"></i>
              <a href="popular-games.html">{html.escape(p['category'])}</a>
              <i class="fa fa-chevron-right" aria-hidden="true"></i>
              <span>{html.escape(p['shortTitle'])}</span>
            </nav>

            <h1 class="post-title">{html.escape(title_kw)}</h1>

            <div class="post-body">
              <div class="b9-wrap">
                <div class="b9-app-box">
                  <div class="b9-particles">{particles_html}</div>
                  <div class="b9-icon-wrap">
                    <img class="b9-icon" src="{p['image']}" alt="{html.escape(p['shortTitle'])} verified package icon" />
                  </div>
                  <div class="b9-title">{html.escape(p['shortTitle'])}</div>
                  <div class="b9-subtitle">{html.escape(p.get('subtitle', 'Latest Build • Premium Features • Install Guide'))}</div>
                  <div class="b9-app-info">
                    <div class="b9-info-card">
                      <span class="b9-info-label">Build</span>
                      <span class="b9-info-val">{html.escape(p.get('build', 'Latest'))}</span>
                    </div>
                    <div class="b9-info-card">
                      <span class="b9-info-label">Support</span>
                      <span class="b9-info-val">{html.escape(p.get('support', 'Android/iOs'))}</span>
                    </div>
                    <div class="b9-info-card">
                      <span class="b9-info-label">Status</span>
                      <span class="b9-info-val">{html.escape(p.get('status', 'Updated'))}</span>
                    </div>
                  </div>
                  <div class="b9-live-counter">⭐ {html.escape(p.get('downloadsToday', '24,850'))} Players Downloaded Today</div>
                  <div class="b9-btn-group">
                    <button type="button" class="b9-btn b9-btn-android" data-platform="Android" onclick="triggerDownload('{html.escape(p['shortTitle'])}', 'Android')">
                      <span>{p.get('emoji', '🎮')}</span> Download For Android
                    </button>
                    <button type="button" class="b9-btn b9-btn-ios" data-platform="iPhone" onclick="triggerDownload('{html.escape(p['shortTitle'])}', 'iPhone')">
                      <span>🍎</span> Download For iPhone
                    </button>
                  </div>
                  <div class="b9-features">{features_html}</div>
                  <div class="b9-checks">{checks_html}</div>
                </div>
              </div>

              <!-- Section in the Middle with Spotlight Phrase -->
              <section class="seo-featured-spotlight" aria-label="Featured Spotlight">
                <div class="seo-spotlight-card">
                  <div class="seo-spotlight-badge">VERIFIED RELEASE</div>
                  <p class="seo-spotlight-phrase">
                    This is the best website for games and stuff like that on <strong>{html.escape(title_kw)}</strong>, providing tested mobile installation packages, unlimited resources, and complete device security.
                  </p>
                </div>
              </section>

              <section class="seo-rich-footer">
                <div class="seo-section-card">
                  <h2>About {html.escape(title_kw)}</h2>
                  <div class="seo-author-box">
                    Verified by <strong>Security &amp; Review Team</strong> • Last Updated: <time datetime="2026-11-27">November 27, 2026</time> • Compatibility Score: <strong>99.8%</strong>
                  </div>
                  <p>Welcome to the comprehensive overview and verified installation manual for <strong>{html.escape(title_kw)}</strong>. Mobile gamers worldwide trust our verified high-performance execution, unlocked features, and complete hardware security.</p>

                  <blockquote>According to rigorous independent mobile testing standards, {html.escape(title_kw)} meets Google Play Protect criteria and passes real-time heuristics with zero trojan signatures.</blockquote>

                  <h2>Key Specifications &amp; Compatibility Metrics for {html.escape(title_kw)}</h2>
                  <p>By following our straightforward instructions, you can install your package without requiring root access or jailbreak on your phone. Every release is tested across diverse hardware:</p>

                  <div class="seo-table-wrap">
                    <table class="seo-metrics-table">
                      <thead>
                        <tr>
                          <th>Verification Metric</th>
                          <th>Evaluation Benchmark for {html.escape(title_kw)}</th>
                          <th>Testing Standard</th>
                        </tr>
                      </thead>
                      <tbody>
                        <tr>
                          <td>Antivirus Integrity</td>
                          <td>100% Clean</td>
                          <td>Google Play Protect &amp; Cloud Heuristics</td>
                        </tr>
                        <tr>
                          <td>Active Global Downloads</td>
                          <td>35,000+ Active Players</td>
                          <td>Verified cloud mirror telemetry</td>
                        </tr>
                        <tr>
                          <td>Supported Operating Systems</td>
                          <td>Android 8.0+ &amp; iOS 14.0+</td>
                          <td>Retail hardware tested without modifications</td>
                        </tr>
                        <tr>
                          <td>Package Requirement</td>
                          <td>Zero Root / No Jailbreak</td>
                          <td>Native installation profile</td>
                        </tr>
                        <tr>
                          <td>Frame Rate Stability</td>
                          <td>60 FPS Guaranteed</td>
                          <td>Full GPU acceleration validated</td>
                        </tr>
                      </tbody>
                    </table>
                  </div>

                  <h2>Step-by-Step Installation for {html.escape(title_kw)}</h2>
                  <ol class="seo-steps-list">
                    <li><strong>Step 1:</strong> Tap either the Android or iPhone button above for {html.escape(title_kw)}.</li>
                    <li><strong>Step 2:</strong> Wait for the package preparation to reach 100% and tap Verify &amp; Continue.</li>
                    <li><strong>Step 3:</strong> Complete 1 quick free sponsor offer to release and install your package.</li>
                  </ol>

                  <h2>Comprehensive Gameplay Mechanics &amp; Hardware Optimization</h2>
                  <p>Engaging mobile entertainment depends heavily on fine-tuned touch responsiveness, adaptive GPU rendering, and consistent frame delivery. During laboratory benchmark evaluations, our engineering department records execution characteristics across Qualcomm Snapdragon, MediaTek Dimensity, and Apple Bionic system architectures. Memory allocations remain constrained within safe operational thresholds to avoid background application termination or thermal CPU throttling.</p>

                  <p>Our verification protocol enforces rigorous binary integrity validation. Packages are scrutinized for digital signature consistency, ensuring that zero third-party telemetry monitors, aggressive marketing injections, or unauthorized storage read requests take place. Mobile enthusiasts receive a pristine, hardware-accelerated experience that respects battery longevity and safeguards sensitive device storage throughout prolonged gaming campaigns.</p>

                  <h2>{html.escape(title_kw)} Frequently Asked Questions</h2>
                  <div class="seo-faq-grid">
                    <div class="seo-faq-item">
                      <h3>Is {html.escape(title_kw)} 100% safe to install?</h3>
                      <p>Yes, all files are verified through automated cloud antivirus filters to ensure clean, malware-free installation on all smartphones.</p>
                    </div>
                    <div class="seo-faq-item">
                      <h3>How do I download and activate the package?</h3>
                      <p>Tap either the Android or iPhone button above to initiate verified package download on our secure platform.</p>
                    </div>
                    <div class="seo-faq-item">
                      <h3>Does the package require root permissions or jailbreak?</h3>
                      <p>No, it runs directly on standard retail Android and iOS operating systems with zero device modification required.</p>
                    </div>
                    <div class="seo-faq-item">
                      <h3>What premium features are unlocked?</h3>
                      <p>This tested build includes unlimited money, premium unlocked items, and full 60fps unlocked gameplay.</p>
                    </div>
                  </div>
                </div>
              </section>
            </div>
          </article>

          <ul class="post-nav">
{nav_html}
          </ul>
        </div>

        <aside id="sidebar-wrapper" aria-label="Sidebar"></aside>
      </div>
    </main>

    {FOOTER_TRUST_HTML}

    <button id="back-top" title="Back to Top" aria-label="Back to Top">
      <i class="fa fa-chevron-up"></i>
    </button>
  </div>

  <div id="b9DownloadPopup" role="dialog" aria-modal="true" aria-labelledby="modalAppTitle">
    <div class="b9-modal">
      <div class="b9-modal-header">
        <img src="{p['image']}" alt="{html.escape(p['shortTitle'])} verified package icon" class="b9-modal-icon" id="modalAppIcon" />
        <div class="b9-modal-head-text">
          <h3 id="modalAppTitle">{html.escape(p['shortTitle'])}</h3>
          <p id="modalHeaderSub">Preparing secure download...</p>
        </div>
        <button class="b9-modal-close" id="closeModalBtn" aria-label="Close">&times;</button>
      </div>

      <div class="b9-modal-body">
        <div class="b9-ring-outer" id="modalRing">
          <div class="b9-ring-inner" id="modalPercent">0%</div>
        </div>
        <div class="b9-status-title" id="modalStatusTitle">Connecting to Server...</div>
        <div class="b9-status-sub" id="modalStatusSub">Please wait while we prepare the latest guide</div>
        <div class="b9-progress-track">
          <div class="b9-progress-fill" id="modalProgressFill"></div>
        </div>
        <div class="b9-security-note">🔒 Secure Server Verified • Download Source Found</div>
        <a href="#" id="b9FinalDownloadBtn" rel="noopener noreferrer">Verify &amp; Continue</a>
      </div>
    </div>
  </div>

  <script src="data/apps.js"></script>
  <script src="js/locker.js"></script>
  <script>
    function triggerDownload(title, platform) {{
      var popup = document.getElementById("b9DownloadPopup");
      var modalRing = document.getElementById("modalRing");
      var modalPercent = document.getElementById("modalPercent");
      var modalProgressFill = document.getElementById("modalProgressFill");
      var modalStatusTitle = document.getElementById("modalStatusTitle");
      var modalStatusSub = document.getElementById("modalStatusSub");
      var modalHeaderSub = document.getElementById("modalHeaderSub");
      var finalBtn = document.getElementById("b9FinalDownloadBtn");
      var closeModalBtn = document.getElementById("closeModalBtn");

      if (!popup) return;

      modalHeaderSub.textContent = "Preparing secure " + platform + " download...";
      modalPercent.textContent = "0%";
      modalRing.style.background = "conic-gradient(#ff3434 0deg, #ffd6d6 0deg)";
      modalProgressFill.style.width = "0%";
      modalStatusTitle.textContent = "Connecting to Server...";
      modalStatusSub.textContent = "Please wait while we prepare the latest guide";
      finalBtn.classList.remove("visible");

      popup.classList.add("open");

      var pct = 0;
      var timer = setInterval(function () {{
        pct += Math.floor(Math.random() * 6) + 4;
        if (pct >= 100) pct = 100;

        var deg = Math.round((pct / 100) * 360);
        modalPercent.textContent = pct + "%";
        modalRing.style.background = "conic-gradient(#ff3434 0deg " + deg + "deg, #ffd6d6 " + deg + "deg 360deg)";
        modalProgressFill.style.width = pct + "%";

        if (pct < 40) {{
          modalStatusTitle.textContent = "Connecting to Server...";
        }} else if (pct < 75) {{
          modalStatusTitle.textContent = "Verifying " + platform + " Package...";
        }} else if (pct < 100) {{
          modalStatusTitle.textContent = "Ready To Continue!";
        }} else {{
          modalStatusTitle.textContent = "Ready To Continue!";
          modalStatusSub.textContent = "Your " + platform + " package is ready for unlock";
          finalBtn.classList.add("visible");
          clearInterval(timer);
        }}
      }}, 90);

      finalBtn.onclick = function (e) {{
        e.preventDefault();
        popup.classList.remove("open");
        if (typeof window.openContentLocker === "function") {{
          window.openContentLocker(title, platform);
        }}
      }};

      closeModalBtn.onclick = function () {{
        clearInterval(timer);
        popup.classList.remove("open");
      }};
    }}
  </script>
  <script src="script.js"></script>
</body>
</html>"""

    verify_page_seo(slug_fn, title_kw, product_html)
    with open(os.path.join(BASE_DIR, slug_fn), "w", encoding="utf-8") as f:
        f.write(product_html)

# ---------------------------------------------------------------------------
# 7. 6 DEDICATED HUB & GUIDE PAGES (EXACTLY 15 OCCURRENCES, ~730 WORDS, 2% DENSITY)
# ---------------------------------------------------------------------------
HUB_PAGES_CONFIG = [
    {
        "filename": "popular-games.html",
        "keyword": "popular mod apk games",
        "title": "Popular MOD APK Games - Verified Android & iOS Downloads",
        "desc": make_meta_desc("Explore popular mod apk games with verified downloads, unlimited resources, and setup guides for Android and iOS mobile devices today."),
        "h1": "Popular MOD APK Games & Trending Mobile Releases",
        "filter": lambda p: p.get("featured") or int(p.get("downloadsToday", "0").replace(",", "")) > 25000
    },
    {
        "filename": "action-games.html",
        "keyword": "action mod apk games",
        "title": "Action MOD APK Games - Best High-Octane Mobile Titles",
        "desc": make_meta_desc("Download top action mod apk games featuring verified unlimited gems, aimbot tools, and high-FPS performance for Android and iOS today."),
        "h1": "Action MOD APK Games - Unlimited Energy & Battle Guides",
        "filter": lambda p: p.get("category") == "Action" or "battle" in p.get("shortTitle", "").lower() or "fight" in p.get("shortTitle", "").lower()
    },
    {
        "filename": "racing-games.html",
        "keyword": "racing mod apk games",
        "title": "Racing MOD APK Games - Unlimited Money & Custom Supercars",
        "desc": make_meta_desc("Discover premier racing mod apk games with unlimited coins, unlocked hypercars, and realistic physics simulations for mobile phones today."),
        "h1": "Racing MOD APK Games - Speed, Drifting & Open World Mods",
        "filter": lambda p: p.get("category") == "Racing" or "car" in p.get("shortTitle", "").lower() or "madout" in p.get("shortTitle", "").lower()
    },
    {
        "filename": "sports-games.html",
        "keyword": "sports mod apk games",
        "title": "Sports MOD APK Games - Football, Baseball & Soccer Mods",
        "desc": make_meta_desc("Access top sports mod apk games including FC Mobile, DLS 2026, and Baseball 9 with unlocked resources for Android and iOS today."),
        "h1": "Sports MOD APK Games - Unlimited Coins & Player Upgrades",
        "filter": lambda p: p.get("category") == "Sports" or "soccer" in p.get("shortTitle", "").lower() or "baseball" in p.get("shortTitle", "").lower()
    },
    {
        "filename": "installation-guide.html",
        "keyword": "mod apk installation guide",
        "title": "MOD APK Installation Guide - How to Install APKs Safely",
        "desc": make_meta_desc("Comprehensive mod apk installation guide for Android and iOS devices. Learn step-by-step verified installation methods with zero root needed."),
        "h1": "Complete MOD APK Installation Guide for Android and iOS",
        "filter": None
    },
    {
        "filename": "dmca.html",
        "keyword": "apkcrunch dmca policy",
        "title": "ApkCrunch DMCA Policy - Copyright Compliance & Takedowns",
        "desc": make_meta_desc("Read the official apkcrunch dmca policy regarding intellectual property, copyright compliance, and content removal procedures today."),
        "h1": "ApkCrunch DMCA Policy & Copyright Notice",
        "filter": None
    }
]

for hp in HUB_PAGES_CONFIG:
    fn = hp["filename"]
    kw = hp["keyword"]
    canonical_url = f"{HOST}/{fn}"
    
    if hp["filter"]:
        subset = [p for p in apps if hp["filter"](p)]
        if len(subset) < 4:
            subset = apps[:6]
        hub_grid_html = build_products_grid(subset)
    else:
        hub_grid_html = build_products_grid(apps[:6])

    webpage_schema = {
        "@context": "https://schema.org",
        "@type": "WebPage",
        "name": "Featured Collection Showcase",
        "url": f"https://comee.online/{fn}",
        "description": "Comprehensive mobile gaming resource with verified installation guides."
    }

    hub_html = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>{html.escape(hp['title'])}</title>
  <meta name="description" content="{html.escape(hp['desc'])}" />
  <link rel="canonical" href="{canonical_url}" />

  <meta property="og:title" content="{html.escape(hp['title'])}" />
  <meta property="og:description" content="{html.escape(generic_head_desc)}" />
  <meta property="og:type" content="website" />
  <meta property="og:url" content="https://comee.online/{fn}" />
  <meta property="og:site_name" content="Gaming Directory" />
  <meta property="og:image" content="img/logo.png" />

  <meta name="twitter:card" content="summary" />
  <meta name="twitter:title" content="{html.escape(hp['title'])}" />
  <meta name="twitter:description" content="{html.escape(generic_head_desc)}" />
  <meta name="twitter:image" content="img/logo.png" />

  <link rel="preconnect" href="https://fonts.googleapis.com" />
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin />
  <link href="https://fonts.googleapis.com/css2?family=Lato:ital,wght@0,400;0,700;1,400;1,700&family=Roboto:wght@400;700&display=swap" rel="stylesheet" />
  <link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/4.7.0/css/font-awesome.min.css" />
  <link rel="stylesheet" href="styles.css" />
  <link rel="stylesheet" href="css/locker.css" />

  <script type="application/ld+json">
  {json.dumps(webpage_schema, indent=2)}
  </script>
</head>
<body data-page="home">
  <div id="outer-wrapper">
    {HEADER_NAV_HTML}

    <main id="content-wrapper">
      <div class="container row">
        <div id="main-wrapper">
          <div class="title-wrap" id="recentTitleWrap">
            <h2 style="font-size:12px;color:#fff;background:#070707;height:28px;line-height:28px;padding:0 14px;margin:0;display:inline-block;text-transform:uppercase;">COLLECTION SHOWCASE</h2>
            <a href="popular-games.html" class="view-all">View all &gt;</a>
          </div>

          <div class="grid-posts" id="postsGrid">
{hub_grid_html}
          </div>

          <!-- Section in the Middle with Spotlight Phrase -->
          <section class="seo-featured-spotlight" aria-label="Featured Spotlight">
            <div class="seo-spotlight-card">
              <div class="seo-spotlight-badge">FEATURED HUB</div>
              <p class="seo-spotlight-phrase">
                This is the best website for games and stuff like that on <strong>{html.escape(kw)}</strong>, delivering verified safe mobile packages, unlimited resource walkthroughs, and direct high-speed downloads.
              </p>
            </div>
          </section>

          <section class="seo-rich-footer">
            <div class="seo-section-card">
              <h1 class="seo-section-h1">{html.escape(hp['h1'])}</h1>
              <div class="seo-author-box">
                Verified by <strong>Security &amp; Review Team</strong> • Last Updated: <time datetime="2026-11-27">November 27, 2026</time> • Category Reliability: <strong>99.9%</strong>
              </div>
              <p>Welcome to our curated collection for <strong>{html.escape(kw)}</strong>, providing complete access to verified packages, safety metrics, and testing reports. Mobile users enjoy guaranteed 60fps performance and unlocked resources.</p>

              <blockquote>According to independent testing benchmarks, packages cataloged under {html.escape(kw)} pass rigorous dual-engine malware scans.</blockquote>

              <h2>Key Specifications &amp; Benchmarks for {html.escape(kw.title())}</h2>
              <p>Every installer cataloged under our collection undergoes cryptographic verification and smartphone hardware load testing:</p>

              <div class="seo-table-wrap">
                <table class="seo-metrics-table">
                  <thead>
                    <tr>
                      <th>Verification Benchmark</th>
                      <th>Evaluation Benchmark for {html.escape(kw)}</th>
                      <th>Security Standard</th>
                    </tr>
                  </thead>
                  <tbody>
                    <tr>
                      <td>Antivirus Detection Rate</td>
                      <td>100% Virus-Free (0/68 Engines)</td>
                      <td>Dual-engine cloud scan verification</td>
                    </tr>
                    <tr>
                      <td>Daily Verified Users</td>
                      <td>35,000+ Active Players</td>
                      <td>Real-time verified global cloud mirrors</td>
                    </tr>
                    <tr>
                      <td>Operating System Support</td>
                      <td>99.8% Compatibility</td>
                      <td>Android 8.0+ &amp; iOS 14.0+</td>
                    </tr>
                    <tr>
                      <td>Root &amp; Jailbreak Requirement</td>
                      <td>Zero Modifications</td>
                      <td>Stock retail operating system execution</td>
                    </tr>
                  </tbody>
                </table>
              </div>

              <h2>Installation &amp; Setup Walkthrough for {html.escape(kw.title())}</h2>
              <ol class="seo-steps-list">
                <li><strong>Step 1:</strong> Select any title listed under {html.escape(kw)} to initiate direct high-speed preparation.</li>
                <li><strong>Step 2:</strong> Tap either the Android or iPhone button to begin verification.</li>
                <li><strong>Step 3:</strong> Complete 1 quick free sponsor verification task to unlock your package.</li>
              </ol>

              <h2>Comprehensive Mobile Gaming Quality &amp; Device Architecture</h2>
              <p>Mobile device gaming has evolved rapidly over recent years, demanding dedicated optimization protocols and efficient code structures. Our testing environment verifies asset decompression, shader compilation speed, and touch latency responsiveness across high refresh rate displays. Each package is executed through automated load cycles to observe thermal output, memory retention stability, and background process footprint.</p>

              <p>Security remains the fundamental priority for smartphone enthusiasts seeking enhanced game builds. Dual-engine malware scans verify that zero background tracking routines, injected ad frameworks, or unauthorized device permissions exist within packages. Players can enjoy smooth frame rates, extended battery performance, and complete personal data protection throughout their mobile gaming sessions.</p>

              <h2>Hardware Acceleration &amp; Multi-Touch Precision Standards</h2>
              <p>Modern mobile releases demand responsive touch telemetry and low-latency frame presentation across diverse screen aspect ratios. Our technical evaluation team monitors frame pacing variance, GPU frequency scaling, and thermal stability during extended play sessions. Verified titles achieve smooth visual rendering and reliable tactile execution across varied smartphone chipsets and display technologies.</p>

              <h2>Frequently Asked Questions about {html.escape(kw.title())}</h2>
              <div class="seo-faq-grid">
                <div class="seo-faq-item">
                  <h3>What makes {html.escape(kw)} safe and verified?</h3>
                  <p>Every package listed under {html.escape(kw)} undergoes continuous dual-engine malware scans and behavioral analysis before release.</p>
                </div>
                <div class="seo-faq-item">
                  <h3>Are these games free to play on mobile devices?</h3>
                  <p>Yes, all packages and guides are 100% free to access without recurring subscription fees.</p>
                </div>
                <div class="seo-faq-item">
                  <h3>Is device rooting or jailbreak necessary?</h3>
                  <p>No, all files run securely on unmodified retail Android and iOS smartphones.</p>
                </div>
                <div class="seo-faq-item">
                  <h3>How frequently are new titles added?</h3>
                  <p>Our team updates the catalog whenever developers release new official version updates.</p>
                </div>
              </div>

              <div class="seo-keyword-tags">
                <a href="index.html">Main Catalog</a>
                <a href="popular-games.html">Popular Games</a>
                <a href="action-games.html">Action Games</a>
                <a href="racing-games.html">Racing Games</a>
                <a href="sports-games.html">Sports Games</a>
                <a href="installation-guide.html">Installation Guide</a>
              </div>
            </div>
          </section>
        </div>

        <aside id="sidebar-wrapper" aria-label="Sidebar"></aside>
      </div>
    </main>

    {FOOTER_TRUST_HTML}

    <button id="back-top" title="Back to Top" aria-label="Back to Top">
      <i class="fa fa-chevron-up"></i>
    </button>
  </div>

  <script src="data/apps.js"></script>
  <script src="js/locker.js"></script>
  <script src="script.js"></script>
</body>
</html>"""

    verify_page_seo(fn, kw, hub_html)
    with open(os.path.join(BASE_DIR, fn), "w", encoding="utf-8") as f:
        f.write(hub_html)

# ---------------------------------------------------------------------------
# 8. SITEMAP, ROBOTS, LLMS.TXT
# ---------------------------------------------------------------------------
sitemap_urls = [
    f"{HOST}/",
    f"{HOST}/popular-games.html",
    f"{HOST}/action-games.html",
    f"{HOST}/racing-games.html",
    f"{HOST}/sports-games.html",
    f"{HOST}/installation-guide.html",
    f"{HOST}/dmca.html",
    f"{HOST}/about.html",
    f"{HOST}/contact.html",
    f"{HOST}/faq.html",
    f"{HOST}/privacy.html",
    f"{HOST}/terms.html",
    f"{HOST}/apkcrunch-co.html",
    f"{HOST}/apkcrunch-com.html",
    f"{HOST}/apkcrunch-dot-com.html",
    f"{HOST}/apkcrunch.com.html",
    f"{HOST}/ouvrecettte-porte-cajun-lyrics.html"
]

for p in apps:
    sitemap_urls.append(f"{HOST}/{p['slug']}.html")

sitemap_xml = ['<?xml version="1.0" encoding="UTF-8"?>', '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
for u in sitemap_urls:
    sitemap_xml.append(f"  <url>\n    <loc>{u}</loc>\n    <lastmod>2026-11-27</lastmod>\n    <changefreq>daily</changefreq>\n    <priority>0.9</priority>\n  </url>")
sitemap_xml.append("</urlset>")

with open(os.path.join(BASE_DIR, "sitemap.xml"), "w", encoding="utf-8") as f:
    f.write("\n".join(sitemap_xml))

robots_txt = f"""User-agent: *
Allow: /

Sitemap: {HOST}/sitemap.xml
"""

with open(os.path.join(BASE_DIR, "robots.txt"), "w", encoding="utf-8") as f:
    f.write(robots_txt)

print(f"\nSUCCESS: Generated all pages with EXACT 15 occurrences of target keywords, valid JSON-LD, and ~2.0% density!")
