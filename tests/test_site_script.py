import re
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

class SiteScriptTests(unittest.TestCase):

    def test_seo_metadata_is_present(self):
        html = (ROOT / "index.html").read_text(encoding="utf-8")
        self.assertIn('name="description"', html)
        self.assertIn('rel="canonical"', html)
        self.assertIn('property="og:title"', html)
        self.assertIn('"@type": "WebSite"', html)

    def test_main_script_has_valid_javascript_syntax(self):
        node = shutil.which("node")
        if not node:
            self.skipTest("Node.js is not installed in this environment")
        html = (ROOT / "index.html").read_text(encoding="utf-8")
        match = re.search(r"<script>(.*?)</script>", html, re.S)
        self.assertIsNotNone(match, "index.html must contain its application script")
        with tempfile.NamedTemporaryFile("w", suffix=".js", encoding="utf-8") as handle:
            handle.write(match.group(1))
            handle.flush()
            result = subprocess.run([node, "--check", handle.name], capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)


    def test_search_includes_roblox_experience_name(self):
        html = (ROOT / "index.html").read_text(encoding="utf-8")
        self.assertIn('String(d.experience||"").toLowerCase().includes(q)', html)
        self.assertIn('Cari kode / game / hadiah', html)



    def test_public_page_does_not_expose_fake_local_admin_panel(self):
        html = (ROOT / "index.html").read_text(encoding="utf-8")
        self.assertNotIn('id="adminLogin"', html)
        self.assertNotIn('id="adminPanel"', html)
        self.assertNotIn('onclick="openAdmin()"', html)
        self.assertIn("Bukan situs resmi Garena", html)

    def test_modern_responsive_homepage_is_present(self):
        html = (ROOT / "index.html").read_text(encoding="utf-8")
        self.assertIn("NEXT-GEN GAMING HUB", html)
        self.assertIn("Satu tempat.", html)
        self.assertIn("5 ROBLOX", html)
        self.assertIn("@media(max-width:680px)", html)
        self.assertIn("prefers-reduced-motion", html)

    def test_mabar_board_uses_on_site_posting_not_github(self):
        html = (ROOT / "index.html").read_text(encoding="utf-8")
        self.assertIn('id="mt-mabar"', html)
        self.assertIn('id="tab-mabar"', html)
        self.assertIn("function loadMabarBoard()", html)
        self.assertIn("function submitMabarPost(event)", html)
        self.assertIn('id="mabarSearch"', html)
        self.assertIn('type="datetime-local"', html)
        self.assertIn("Pilih jadwal antara sekarang dan 30 hari ke depan.", html)
        self.assertIn("POSTING LANGSUNG DI AL345", html)
        self.assertIn("ID Squad AL345", html)
        self.assertIn('headers:supabaseHeaders()', html)
        self.assertIn('Prefer":"return=representation', html)
        self.assertIn('const SUPABASE_URL="https://qvbilbkbhoruztqisdoa.supabase.co"', html)
        self.assertIn('const SUPABASE_KEY="sb_publishable_', html)
        self.assertIn('"/rest/v1/mabar_posts"', html)
        self.assertIn('function startMabarAutoRefresh()', html)
        self.assertIn('setInterval(()=>{const tab=document.getElementById("tab-mabar")', html)
        self.assertIn('id="mabarWebsite"', html)
        self.assertIn('MABAR_COOLDOWN_KEY="al345_mabar_last_post_v1"', html)
        self.assertIn('if(mabarRequestInFlight)return;', html)
        self.assertIn('Mohon tunggu ', html)
        self.assertIn('Date.now()+30*86400000', html)
        mabar_script = html[html.index('const SUPABASE_URL'):html.index('let deferredInstallPrompt=null;')]
        self.assertNotIn("api.github.com", mabar_script)
        self.assertNotIn("github.com", mabar_script)
        self.assertNotIn("issues/new", mabar_script)
        self.assertNotIn('id="mt-aibuild"', html)
        self.assertNotIn('id="mt-gacha"', html)
        self.assertIn("Jangan pernah kirim password atau OTP", html)

    def test_official_redemption_links_are_correct(self):
        html = (ROOT / "index.html").read_text(encoding="utf-8")
        self.assertIn("https://genshin.hoyoverse.com/en/gift", html)
        self.assertIn("https://hsr.hoyoverse.com/gift", html)
        self.assertIn("kode promo dan item virtual Roblox ditukar melalui roblox.com/redeem", html)
        self.assertIn("https://m.mobilelegends.com/en/codexchange", html)

    def test_redeem_code_cards_offer_github_issue_reporting(self):
        html = (ROOT / "index.html").read_text(encoding="utf-8")
        self.assertIn('d.status==="aktif"&&d.verified===true', html)
        self.assertIn("uniqueItems", html)
        self.assertIn("issues/new?title=", html)
        self.assertIn("LAPORKAN KODE INI VIA GITHUB", html)
        self.assertIn("Jangan pernah kirim password atau OTP", html)
        self.assertIn("encodeURIComponent", html)

    def test_public_policy_pages_and_crawler_files_exist(self):
        for name in ("about.html", "privacy.html", "disclaimer.html", "robots.txt", "sitemap.xml"):
            self.assertTrue((ROOT / name).is_file(), f"{name} must exist")
        html = (ROOT / "index.html").read_text(encoding="utf-8")
        self.assertIn('href="about.html"', html)
        self.assertIn('href="privacy.html"', html)
        self.assertIn('href="disclaimer.html"', html)
        privacy = (ROOT / "privacy.html").read_text(encoding="utf-8").lower()
        self.assertIn("iklan", privacy)
        self.assertIn("localstorage", privacy)
        self.assertIn("Posting Cari Mabar", privacy)
        self.assertIn("supabase", privacy)
        self.assertIn("24 jam", privacy)

    def test_progressive_web_app_files_and_registration_exist(self):
        html = (ROOT / "index.html").read_text(encoding="utf-8")
        self.assertIn('rel="manifest"', html)
        self.assertIn('navigator.serviceWorker.register("./sw.js")', html)
        self.assertIn('id="installAppBtn"', html)
        manifest = __import__("json").loads((ROOT / "manifest.webmanifest").read_text(encoding="utf-8"))
        self.assertEqual(manifest["display"], "standalone")
        self.assertTrue((ROOT / "sw.js").is_file())
        self.assertTrue((ROOT / "icon.svg").is_file())
        node = shutil.which("node")
        if node:
            result = subprocess.run([node, "--check", str(ROOT / "sw.js")], capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stderr)

    def test_offline_navigation_keeps_each_cached_page(self):
        worker = (ROOT / "sw.js").read_text(encoding="utf-8")
        self.assertIn('cache.put(request,response.clone())', worker)
        self.assertIn('caches.match(request,{ignoreSearch:true})', worker)
        self.assertIn('"./about.html"', worker)
        self.assertIn('"./privacy.html"', worker)
        self.assertIn('"./disclaimer.html"', worker)

    def test_event_status_uses_jakarta_local_date(self):
        html = (ROOT / "index.html").read_text(encoding="utf-8")
        self.assertIn('timeZone:"Asia/Jakarta"', html)
        self.assertIn('formatToParts(new Date())', html)

    def test_dynamic_data_sources_are_connected(self):
        html = (ROOT / "index.html").read_text(encoding="utf-8")
        self.assertIn('fetch("data/redeem-codes.json', html)
        self.assertIn('fetch("data/game-spotlight.json', html)
        self.assertIn('fetch("data/roblox-trending.json', html)
        self.assertIn('fetch("data/game-updates.json', html)

if __name__ == "__main__":
    unittest.main()
