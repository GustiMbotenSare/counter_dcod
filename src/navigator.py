import asyncio
import random
from src.humanizer import Humanizer


class DicodingNavigator:
    """
    Navigator khusus untuk platform Dicoding.
    Menangani: Login, popup handler, navigasi modul, deteksi quiz.
    """

    def __init__(self, page, humanizer: Humanizer):
        self.page = page
        self.h = humanizer
        self.visited_urls = set()  # Tracking URL agar tidak loop

    # ──────────────────────────────────────────────
    #  LOGIN via Dicoding Form (Email + Password)
    # ──────────────────────────────────────────────

    async def login(self, email: str, password: str):
        """
        Login ke Dicoding menggunakan form bawaan web.
        """
        print("[Nav] Membuka halaman login Dicoding...")
        await self.page.goto("https://www.dicoding.com/login", wait_until="domcontentloaded", timeout=60000)
        await self.h.think(1.5, 3.0)

        # Cek apakah sudah login
        if "/login" not in self.page.url:
            print("[Nav] Sudah login, skip login step.")
            return

        # -- Input Email --
        print("[Nav] Mengisi email...")
        email_input = self.page.locator('input[type="email"], input[name="email"], input[placeholder*="Email"]').first
        await email_input.wait_for(state="visible", timeout=15000)
        await self.h.reaction()
        await self.h.human_click_element(email_input)
        for char in email:
            await self.page.keyboard.press(char)
            await asyncio.sleep(random.uniform(0.04, 0.12))
        await self.h.think(0.3, 0.8)

        # -- Input Password --
        print("[Nav] Mengisi password...")
        pass_input = self.page.locator('input[type="password"], input[name="password"], input[placeholder*="Password"]').first
        await pass_input.wait_for(state="visible", timeout=15000)
        await self.h.human_click_element(pass_input)
        for char in password:
            await self.page.keyboard.press(char)
            await asyncio.sleep(random.uniform(0.04, 0.12))
        await self.h.think(0.5, 1.5)

        # -- Klik tombol 'Masuk' --
        print("[Nav] Klik tombol 'Masuk'...")
        masuk_btn = self.page.locator('button:has-text("Masuk"), input[type="submit"]').first
        await self.h.human_click_element(masuk_btn)

        print("[Nav] Menunggu login selesai...")
        try:
            await self.page.wait_for_load_state("networkidle", timeout=30000)
        except Exception:
            pass  # Timeout OK, cek URL saja
        await self.h.think(2.0, 3.0)

        # Handle popup browser lain
        await self.handle_browser_popup()

        current_url = self.page.url
        if "/login" not in current_url:
            print("[Nav] Login berhasil!")
        else:
            print("[Nav] WARNING: Masih di halaman login. Cek email/password.")

    async def handle_browser_popup(self):
        """
        Menangani popup 'Akun Terdeteksi Pada Browser Lain'.
        Klik 'Lanjut di browser ini' jika muncul.
        """
        try:
            lanjut_btn = self.page.locator(
                'a:has-text("Lanjut di browser ini"), '
                'button:has-text("Lanjut di browser ini")'
            ).first
            await lanjut_btn.wait_for(state="visible", timeout=5000)
            print("[Nav] Popup 'Browser lain' muncul. Klik 'Lanjut di browser ini'...")
            await self.h.think(0.5, 1.5)
            await self.h.human_click_element(lanjut_btn)
            await self.page.wait_for_load_state("networkidle", timeout=15000)
            await self.h.think(1.0, 2.0)
            print("[Nav] Popup berhasil di-handle.")
        except Exception:
            pass

    async def dismiss_any_popup(self):
        """
        Dismiss semua jenis popup yang bisa muncul di halaman Dicoding:
        - 'Simpan Hasil Penjelasan AI' (klik X atau Lanjutkan)
        - Popup streak belajar (klik Lanjut belajar)
        - Popup promo/info (klik X)
        """
        # 1. Popup "Simpan Hasil Penjelasan AI" — klik Lanjutkan atau X
        try:
            lanjutkan_btn = self.page.locator('button:has-text("Lanjutkan")').first
            if await lanjutkan_btn.count() > 0 and await lanjutkan_btn.is_visible():
                print("[Nav] Popup 'Simpan Hasil AI' terdeteksi. Klik 'Lanjutkan'...")
                await lanjutkan_btn.click(timeout=3000)
                await asyncio.sleep(1.5)
                return
        except Exception:
            pass

        # 2. Popup streak — klik "Lanjut belajar"
        try:
            streak_btn = self.page.locator('button:has-text("Lanjut belajar")').first
            if await streak_btn.count() > 0 and await streak_btn.is_visible():
                print("[Nav] Popup streak terdeteksi. Klik 'Lanjut belajar'...")
                await streak_btn.click(timeout=3000)
                await asyncio.sleep(1.5)
                return
        except Exception:
            pass

        # 3. Popup generik — klik tombol X yang visible (bukan chat widget)
        try:
            # Cari semua tombol close yang visible
            close_buttons = self.page.locator(
                '.modal.show button.close, '
                '.modal.show [aria-label="Close"], '
                '[class*="modal"] button[class*="close"]'
            )
            count = await close_buttons.count()
            for i in range(count):
                btn = close_buttons.nth(i)
                if await btn.is_visible():
                    print("[Nav] Popup terdeteksi. Klik close...")
                    await btn.click(timeout=3000)
                    await asyncio.sleep(1)
                    return
        except Exception:
            pass

    # ──────────────────────────────────────────────
    #  NAVIGASI DASHBOARD
    # ──────────────────────────────────────────────

    async def go_to_dashboard(self, dashboard_url: str):
        """Membuka halaman dashboard progress kelas."""
        print(f"[Nav] Membuka dashboard: {dashboard_url}")
        await self.page.goto(dashboard_url, wait_until="domcontentloaded", timeout=60000)
        await self.h.think(1.5, 3.0)
        await self.handle_browser_popup()

    async def pick_first_incomplete_course(self) -> bool:
        """
        Dari dashboard, klik 'Lanjut belajar' atau 'Mulai belajar'.
        Mengambil href link dan navigasi langsung jika klik biasa gagal.
        """
        current_url = self.page.url

        # Coba 'Lanjut belajar' dulu
        lanjut_btn = self.page.locator('a:has-text("Lanjut belajar")').first
        if await lanjut_btn.count() > 0:
            # Ambil href langsung untuk backup
            href = await lanjut_btn.get_attribute("href")
            print(f"[Nav] Ditemukan 'Lanjut belajar' -> href: {href}")

            # Coba klik dulu
            await self.h.human_click_element(lanjut_btn)
            await self.page.wait_for_load_state("networkidle", timeout=15000)
            await self.h.think(1.5, 2.5)

            # Cek apakah URL berubah
            if self.page.url != current_url and "/digdayabi" not in self.page.url:
                await self.handle_browser_popup()
                print(f"[Nav] Berhasil masuk course: {self.page.url}")
                return True

            # Klik tidak berhasil pindah, navigasi langsung via href
            if href:
                full_url = href if href.startswith("http") else f"https://www.dicoding.com{href}"
                print(f"[Nav] Klik tidak berpindah, navigasi langsung ke: {full_url}")
                await self.page.goto(full_url, wait_until="domcontentloaded", timeout=60000)
                await self.h.think(1.5, 3.0)
                await self.handle_browser_popup()
                print(f"[Nav] Sekarang di: {self.page.url}")
                return True

        # Fallback: 'Mulai belajar'
        mulai_btn = self.page.locator('a:has-text("Mulai belajar")').first
        if await mulai_btn.count() > 0:
            href = await mulai_btn.get_attribute("href")
            print(f"[Nav] Ditemukan 'Mulai belajar' -> href: {href}")

            await self.h.human_click_element(mulai_btn)
            await self.page.wait_for_load_state("networkidle", timeout=15000)
            await self.h.think(1.5, 2.5)

            if self.page.url != current_url and "/digdayabi" not in self.page.url:
                await self.handle_browser_popup()
                return True

            if href:
                full_url = href if href.startswith("http") else f"https://www.dicoding.com{href}"
                print(f"[Nav] Navigasi langsung ke: {full_url}")
                await self.page.goto(full_url, wait_until="domcontentloaded", timeout=60000)
                await self.h.think(1.5, 3.0)
                await self.handle_browser_popup()
                return True

        print("[Nav] Tidak ditemukan course.")
        return False

    # ──────────────────────────────────────────────
    #  SIDEBAR — Buka dan Ambil Daftar Modul
    # ──────────────────────────────────────────────

    async def open_sidebar(self):
        """
        Membuka sidebar daftar modul.
        Tombol: floating dark pill button dengan icon hamburger (3 garis)
        di pojok kanan atas halaman course.
        """
        # Cek apakah sidebar sudah terbuka (ada teks 'Daftar Modul' yang visible)
        modul_tab = self.page.locator('text="Daftar Modul"')
        visible_tabs = []
        for i in range(await modul_tab.count()):
            if await modul_tab.nth(i).is_visible():
                visible_tabs.append(i)

        if visible_tabs:
            print("[Nav] Sidebar sudah terbuka.")
            return True

        print("[Nav] Mencari tombol sidebar...")

        # Strategi 1: Cari tombol dengan aria-label atau class terkait sidebar/curriculum
        selectors_to_try = [
            'button[aria-label*="curriculum"]',
            'button[aria-label*="sidebar"]',
            'button[aria-label*="menu"]',
            'button[aria-label*="modul"]',
            '[class*="toggle-sidebar"]',
            '[class*="sidebar-toggle"]',
            '[class*="curriculum-toggle"]',
            '[class*="toggle-curriculum"]',
            '[class*="btn-sidebar"]',
        ]

        for selector in selectors_to_try:
            btn = self.page.locator(selector).first
            if await btn.count() > 0:
                try:
                    await btn.click(timeout=3000)
                    await asyncio.sleep(1.5)
                    print(f"[Nav] Sidebar dibuka via selector: {selector}")
                    return True
                except Exception:
                    continue

        # Strategi 2: Cari semua button di halaman dan cari yang di pojok kanan
        # Tombol sidebar Dicoding adalah floating button gelap di kanan atas
        print("[Nav] Mencoba klik tombol sidebar via posisi...")
        try:
            # Berdasarkan screenshot: tombol ada di ujung kanan halaman, sekitar y=90
            # Viewport kita 1366x768, tombol biasanya di posisi x mendekati viewport width
            viewport = self.page.viewport_size
            if viewport:
                # Klik di area pojok kanan atas (floating button)
                click_x = viewport["width"] - 15  # 15px dari kanan
                click_y = 90  # Sekitar 90px dari atas
                print(f"[Nav] Klik posisi ({click_x}, {click_y})...")
                await self.page.mouse.click(click_x, click_y)
                await asyncio.sleep(2.0)

                # Verifikasi sidebar terbuka
                for i in range(await modul_tab.count()):
                    if await modul_tab.nth(i).is_visible():
                        print("[Nav] Sidebar berhasil dibuka!")
                        return True

                # Coba sedikit ke bawah
                click_y = 105
                print(f"[Nav] Retry klik posisi ({click_x}, {click_y})...")
                await self.page.mouse.click(click_x, click_y)
                await asyncio.sleep(2.0)

                for i in range(await modul_tab.count()):
                    if await modul_tab.nth(i).is_visible():
                        print("[Nav] Sidebar berhasil dibuka!")
                        return True
        except Exception as e:
            print(f"[Nav] Error saat klik sidebar: {e}")

        print("[Nav] WARNING: Tidak bisa membuka sidebar.")
        return False

    async def get_module_links(self) -> list:
        """
        Mengambil semua link modul dari sidebar course.
        Juga deteksi modul yang sudah selesai (completed) untuk di-skip.
        """
        sidebar_opened = await self.open_sidebar()
        if not sidebar_opened:
            return []

        await asyncio.sleep(1.5)

        # Ambil semua link tutorial dari halaman
        links = self.page.locator('a[href*="/tutorials/"]')
        count = await links.count()

        modules = []
        seen_urls = set()
        completed_count = 0

        for i in range(count):
            link = links.nth(i)
            href = await link.get_attribute("href")

            try:
                text = (await link.inner_text()).strip()
            except Exception:
                continue

            if not href or not text:
                continue

            clean_text = text.replace("(Gratis)", "").strip()
            if not clean_text:
                continue

            if not href.startswith("http"):
                href = f"https://www.dicoding.com{href}"

            base_url = href.split("?")[0]
            if base_url not in seen_urls:
                seen_urls.add(base_url)

                # Deteksi apakah modul sudah selesai (checkmark/completed indicator)
                is_completed = False
                try:
                    # Dicoding menandai modul selesai dengan icon check atau class tertentu
                    parent = link.locator("xpath=..")
                    parent_html = await parent.evaluate("el => el.innerHTML")
                    # Cari indikator: checkmark icon, class completed/done/visited
                    if any(marker in parent_html.lower() for marker in [
                        "check", "completed", "done", "visited", "✓", "fa-check"
                    ]):
                        is_completed = True
                        completed_count += 1
                except Exception:
                    pass

                modules.append({
                    "title": clean_text,
                    "url": href,
                    "completed": is_completed
                })

        print(f"[Nav] Ditemukan {len(modules)} modul dalam course ini.")
        return modules

    # ──────────────────────────────────────────────
    #  KONTEN — Ekstraksi dan Deteksi
    # ──────────────────────────────────────────────

    async def get_course_name(self) -> str:
        """
        Mengambil nama kelas/course dari header halaman course.
        Biasanya ada di pojok kiri atas (contoh: 'Belajar Back-End Pemula dengan Python').
        """
        try:
            # Coba ambil dari link/teks di header atas
            header = self.page.locator('a:has-text("Belajar"), a:has-text("Memulai"), a:has-text("Menjadi")').first
            if await header.count() > 0:
                name = (await header.inner_text()).strip()
                if name and len(name) > 5:
                    return name

            # Fallback: ambil dari title halaman
            page_title = await self.page.title()
            if page_title and "Dicoding" in page_title:
                # Format: "Modul X - Kelas Y | Dicoding"
                parts = page_title.split("|")
                if len(parts) > 0:
                    return parts[0].strip()

            return "Unknown Course"
        except Exception:
            return "Unknown Course"

    async def extract_page_content(self) -> dict:
        """Mengekstrak konten utama dari halaman course."""
        title = ""
        title_el = self.page.locator("h2, h3").first
        if await title_el.count() > 0:
            title = (await title_el.inner_text()).strip()

        content_area = self.page.locator(".tutorial-content, .curriculum-content, article, main")
        if await content_area.count() > 0:
            content = await content_area.first.inner_text()
        else:
            paragraphs = await self.page.locator("p").all_inner_texts()
            content = "\n".join(paragraphs)

        return {"title": title, "content": content.strip()}

    async def detect_page_type(self) -> str:
        """
        Mendeteksi tipe halaman: 'material' atau 'quiz'.
        Quiz Dicoding punya keyword spesifik:
        - 'syarat nilai kelulusan'
        - 'durasi ujian'
        - 'selamat mengerjakan'
        - 'kuis ini bertujuan'
        """
        try:
            page_text = await self.page.inner_text("body")
            page_text_lower = page_text.lower()

            quiz_keywords = [
                "syarat nilai kelulusan",
                "durasi ujian",
                "selamat mengerjakan",
                "kuis ini bertujuan",
            ]

            for keyword in quiz_keywords:
                if keyword in page_text_lower:
                    return "quiz"
        except Exception:
            pass

        return "material"

    # ──────────────────────────────────────────────
    #  NAVIGASI — Pindah ke Modul
    # ──────────────────────────────────────────────

    async def navigate_to_module(self, url: str) -> str:
        """
        Navigasi ke URL modul. SPEEDRUN: timeout 15 detik.
        Return: 'ok', 'skipped', 'locked', 'error'
        """
        base_url = url.split("?")[0]

        if base_url in self.visited_urls:
            return "skipped"

        self.visited_urls.add(base_url)

        try:
            await self.page.goto(url, wait_until="domcontentloaded", timeout=15000)
        except Exception as e:
            error_str = str(e)
            if "closed" in error_str.lower():
                print(f"[Nav] Error navigasi: {e}")
                return "error"
            if "ERR_ABORTED" in error_str:
                await asyncio.sleep(1)
            elif "Timeout" in error_str:
                pass  # Halaman sudah cukup loaded
            else:
                print(f"[Nav] Error navigasi: {e}")
                return "error"

        await asyncio.sleep(1)
        await self.dismiss_any_popup()

        # Cek locked
        is_locked = await self.handle_locked_warning()
        if is_locked:
            return "locked"

        return "ok"

    async def handle_locked_warning(self) -> bool:
        """
        Handle popup warning 'Untuk bisa mengakses materi X, mohon selesaikan materi Y'.
        Klik OK untuk menutup popup.
        Return: True jika popup muncul (halaman terkunci).
        """
        try:
            # Cek apakah ada popup warning
            warning_text = self.page.locator('text="mohon selesaikan materi"')
            ok_btn = self.page.locator('button:has-text("OK"), a:has-text("OK")').first

            if await warning_text.count() > 0:
                print("[Nav] WARNING: Halaman terkunci! Perlu selesaikan quiz sebelumnya.")

                # Klik OK untuk menutup popup
                if await ok_btn.count() > 0:
                    await ok_btn.click()
                    await asyncio.sleep(1)
                else:
                    await self.page.keyboard.press("Escape")
                    await asyncio.sleep(1)

                return True
        except Exception:
            pass
        return False
