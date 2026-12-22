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
        self.assertIn("Gaming Universe", html)

    def test_main_script_has_valid_javascript_syntax(self):
        node = shutil.which("node")
        if not node:
            self.skipTest("Node.js is not installed in this environment")
        for filename in ("gaming.html", "panduan.html", "admin.html"):
            html = (ROOT / filename).read_text(encoding="utf-8")
            scripts = re.finditer(r"<script\b([^>]*)>([\s\S]*?)</script>", html, re.I)
            for index, match in enumerate(scripts):
                attrs, source = match.group(1), match.group(2).strip()
                if not source or "application/ld+json" in attrs.lower():
                    continue
                with tempfile.NamedTemporaryFile("w", suffix=".js", encoding="utf-8") as handle:
                    handle.write(source)
                    handle.flush()
                    result = subprocess.run([node, "--check", handle.name], capture_output=True, text=True)
                self.assertEqual(result.returncode, 0, f"{filename} inline script {index}: {result.stderr}")
        for filename in ("visitor.js", "sw.js"):
            result = subprocess.run([node, "--check", str(ROOT / filename)], capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, f"{filename}: {result.stderr}")

    def test_search_includes_roblox_experience_name(self):
        html = (ROOT / "gaming.html").read_text(encoding="utf-8")
        self.assertIn('String(d.experience||"").toLowerCase().includes(q)', html)
        self.assertIn('Cari kode / game / hadiah', html)



    def test_public_page_does_not_expose_fake_local_admin_panel(self):
        html = (ROOT / "index.html").read_text(encoding="utf-8")
        self.assertNotIn('id="adminLogin"', html)
        self.assertNotIn('id="adminPanel"', html)
        self.assertNotIn('onclick="openAdmin()"', html)
        self.assertIn("Platform independen", html)

    def test_modern_responsive_homepage_is_present(self):
        html = (ROOT / "index.html").read_text(encoding="utf-8")
        self.assertIn("Gaming Universe", html)
        self.assertIn("Jelajahi AL345", html)
        self.assertIn("Kode redeem game,", html)
        self.assertIn("@media(max-width:800px)", html)
        self.assertIn("prefers-reduced-motion", html)

    def test_mabar_board_uses_supabase_shared_database(self):
        html = (ROOT / "gaming.html").read_text(encoding="utf-8")
        self.assertIn('id="mt-mabar"', html)
        self.assertIn('id="tab-mabar"', html)
        self.assertIn("function loadMabarBoard()", html)
        self.assertIn("function submitMabarPost(event)", html)
        self.assertIn('id="mabarSearch"', html)
        self.assertIn('type="datetime-local"', html)
        self.assertIn("SUPABASE_URL", html)
        self.assertIn("SUPABASE_ANON_KEY", html)
        self.assertIn("rest/v1/mabar_posts", html)
        self.assertIn("setInterval", html)
        self.assertIn("navigator.share", html)
        self.assertNotIn('id="mt-aibuild"', html)
        self.assertNotIn('id="mt-gacha"', html)
        self.assertIn("Jangan pernah kirim password atau OTP", html)
        sql = (ROOT / "supabase/mabar.sql").read_text(encoding="utf-8")
        self.assertIn("enable row level security", sql.lower())
        self.assertIn("for select", sql.lower())
        self.assertIn("for insert", sql.lower())
        self.assertIn("interval '24 hours'", sql.lower())
        self.assertIn("revoke update, delete", sql.lower())

    def test_official_redemption_links_are_correct(self):
        html = (ROOT / "gaming.html").read_text(encoding="utf-8")
        self.assertIn("https://genshin.hoyoverse.com/en/gift", html)
        self.assertIn("https://hsr.hoyoverse.com/gift", html)
        self.assertIn("kode promo dan item virtual Roblox ditukar melalui roblox.com/redeem", html)
        self.assertIn("https://m.mobilelegends.com/en/codexchange", html)

    def test_redeem_code_cards_offer_github_issue_reporting(self):
        html = (ROOT / "gaming.html").read_text(encoding="utf-8")
        self.assertIn('d.status==="aktif"&&(d.verified===true||d.verified===1)', html)
        self.assertNotIn('d.status==="ragu"', html)
        self.assertIn("Belum ada kode redeem aktif yang dapat dikonfirmasi", html)
        self.assertIn("uniqueItems", html)
        self.assertIn("issues/new?title=", html)
        self.assertIn("LAPORKAN KODE INI VIA GITHUB", html)
        self.assertIn("Jangan pernah kirim password atau OTP", html)
        self.assertIn("encodeURIComponent", html)

    def test_shared_visitor_counter_is_loaded_on_all_public_pages(self):
        public_pages = (
            "index.html", "gaming.html", "panduan.html", "about.html",
            "privacy.html", "disclaimer.html",
            "cara-mengatasi-lag-game-android.html",
            "cara-menghitung-win-rate-mobile-legends.html",
            "generator-nickname-game.html",
            "cara-mengatasi-ping-tinggi-game-android.html",
            "cara-setting-sensitivitas-free-fire.html",
            "cara-mengurangi-recoil-pubg-mobile.html",
            "cara-mengatasi-roblox-tidak-bisa-login.html",
        )
        for page in public_pages:
            html = (ROOT / page).read_text(encoding="utf-8")
            self.assertIn('src="visitor.js"', html, page)
        privacy = (ROOT / "privacy.html").read_text(encoding="utf-8")
        self.assertIn("Statistik kunjungan", privacy)
        self.assertIn("SHA-256", privacy)
        for page in ("privacy.html", "disclaimer.html"):
            policy = (ROOT / page).read_text(encoding="utf-8")
            self.assertIn("connect-src 'self' https://qvbilbkbhoruztqisdoa.supabase.co", policy)

    def test_shared_visitor_counter_records_page_views_once(self):
        home = (ROOT / "index.html").read_text(encoding="utf-8")
        gaming = (ROOT / "gaming.html").read_text(encoding="utf-8")
        guide = (ROOT / "panduan.html").read_text(encoding="utf-8")
        visitor = (ROOT / "visitor.js").read_text(encoding="utf-8")
        worker = (ROOT / "sw.js").read_text(encoding="utf-8")
        self.assertIn('src="visitor.js"', home)
        self.assertIn('src="visitor.js"', gaming)
        self.assertIn('src="visitor.js"', guide)
        self.assertIn('id="visitorToday"', home)
        self.assertIn("al345_record_visit", visitor)
        self.assertNotIn("recordMenuVisit", gaming)
        self.assertIn('"./visitor.js"', worker)

    def test_guide_tools_and_direct_routes_are_connected(self):
        html = (ROOT / "panduan.html").read_text(encoding="utf-8")
        for function in ("makeNick", "calcWin", "calcPity", "convertSens", "renderTier", "makePrompt"):
            self.assertIn("function " + function + "(", html)
        for tool in ("nickname", "winrate", "pity", "sensitivity", "tierlist", "avatar"):
            self.assertIn('id="tool-' + tool + '"', html)
        self.assertIn('params.get("tool")', html)
        self.assertIn("copyToolText", html)
        self.assertIn('id="eventFeed"', html)
        self.assertIn("async function loadEventFeed()", html)
        self.assertIn('data/game-updates.json?ts=', html)

    def test_admin_dashboard_is_protected_and_read_only(self):
        html = (ROOT / "admin.html").read_text(encoding="utf-8")
        self.assertIn('name="robots" content="noindex,nofollow"', html)
        self.assertIn('client.rpc("is_alb345_admin")', html)
        self.assertIn('client.rpc("al345_visitor_stats")', html)
        self.assertIn('client.from("mabar_posts")', html)
        self.assertIn('id="adminToday"', html)
        self.assertIn('id="adminTotal"', html)
        self.assertIn('id="adminMabarList"', html)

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
        self.assertIn("posting cari mabar", privacy)
        self.assertIn("supabase", privacy)
        self.assertIn("database supabase", privacy)
        self.assertIn("24 jam", privacy)

    def test_progressive_web_app_files_and_registration_exist(self):
        html = (ROOT / "gaming.html").read_text(encoding="utf-8")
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
        for page in ("cara-mengatasi-lag-game-android.html", "cara-menghitung-win-rate-mobile-legends.html", "generator-nickname-game.html", "cara-mengatasi-ping-tinggi-game-android.html", "cara-setting-sensitivitas-free-fire.html", "cara-mengurangi-recoil-pubg-mobile.html", "cara-mengatasi-roblox-tidak-bisa-login.html"):
            self.assertIn('"./' + page + '"', worker)

    def test_event_status_uses_jakarta_local_date(self):
        html = (ROOT / "gaming.html").read_text(encoding="utf-8")
        self.assertIn('timeZone:"Asia/Jakarta"', html)
        self.assertIn('formatToParts(new Date())', html)

    def test_dynamic_data_sources_are_connected(self):
        html = (ROOT / "gaming.html").read_text(encoding="utf-8")
        self.assertIn('fetch("data/redeem-codes.json', html)
        self.assertIn('fetch("data/game-spotlight.json', html)
        self.assertIn('fetch("data/roblox-trending.json', html)
        self.assertIn('fetch("data/game-updates.json', html)
        self.assertIn('if(["kode","update","mabar","kalkulator"].includes(tab))showTab(tab)', html)
        self.assertNotIn("const intro=document.createElement('section')", html)

if __name__ == "__main__":
    unittest.main()
