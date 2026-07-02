import asyncio
import random
import math


class Humanizer:
    """
    Mensimulasikan perilaku manusia: pergerakan mouse (Bezier curve),
    scrolling pattern, dan delay kognitif.
    """

    def __init__(self, page):
        self.page = page

    # ──────────────────────────────────────────────
    #  MOUSE MOVEMENT — Bezier Curve (Natural Path)
    # ──────────────────────────────────────────────

    @staticmethod
    def _bezier_point(t, p0, p1, p2, p3):
        """Menghitung satu titik pada kurva Bezier kubik."""
        u = 1 - t
        return (
            u**3 * p0[0] + 3 * u**2 * t * p1[0] + 3 * u * t**2 * p2[0] + t**3 * p3[0],
            u**3 * p0[1] + 3 * u**2 * t * p1[1] + 3 * u * t**2 * p2[1] + t**3 * p3[1],
        )

    async def human_move_to(self, x, y, steps=None):
        """
        Menggerakkan mouse dari posisi sekarang ke (x, y)
        mengikuti jalur kurva Bezier — seperti tangan manusia.
        """
        # Dapatkan posisi mouse saat ini (default tengah viewport)
        current = await self.page.evaluate("() => ({x: window._mouseX || 640, y: window._mouseY || 384})")
        start = (current["x"], current["y"])
        end = (x, y)

        # Hitung jarak untuk menentukan jumlah steps
        dist = math.sqrt((end[0] - start[0])**2 + (end[1] - start[1])**2)
        if steps is None:
            steps = max(15, int(dist / 8))  # Semakin jauh, semakin banyak step

        # Buat 2 control point acak untuk membentuk lengkungan natural
        cp1 = (
            start[0] + random.uniform(0.2, 0.5) * (end[0] - start[0]) + random.randint(-50, 50),
            start[1] + random.uniform(0.2, 0.5) * (end[1] - start[1]) + random.randint(-50, 50),
        )
        cp2 = (
            start[0] + random.uniform(0.5, 0.8) * (end[0] - start[0]) + random.randint(-30, 30),
            start[1] + random.uniform(0.5, 0.8) * (end[1] - start[1]) + random.randint(-30, 30),
        )

        # Bergerak sepanjang kurva
        for i in range(1, steps + 1):
            t = i / steps
            # Sedikit variasi kecepatan (awal lambat, tengah cepat, akhir lambat)
            t = t * t * (3 - 2 * t)  # Smoothstep easing
            px, py = self._bezier_point(t, start, cp1, cp2, end)
            await self.page.mouse.move(px, py)
            await asyncio.sleep(random.uniform(0.005, 0.02))

        # Track posisi terakhir mouse di browser
        await self.page.evaluate(f"() => {{ window._mouseX = {x}; window._mouseY = {y}; }}")

    async def human_click(self, x, y):
        """Gerakkan mouse secara natural lalu klik."""
        await self.human_move_to(x, y)
        await asyncio.sleep(random.uniform(0.05, 0.2))  # Micro-delay sebelum klik
        await self.page.mouse.click(x, y)

    async def human_click_element(self, locator):
        """Gerakkan mouse ke elemen lalu klik secara natural."""
        box = await locator.bounding_box()
        if box:
            # Klik di posisi random dalam area elemen (bukan selalu tengah)
            target_x = box["x"] + random.uniform(box["width"] * 0.2, box["width"] * 0.8)
            target_y = box["y"] + random.uniform(box["height"] * 0.25, box["height"] * 0.75)
            await self.human_click(target_x, target_y)
        else:
            # Fallback jika bounding box tidak tersedia
            await locator.click()

    # ──────────────────────────────────────────────
    #  SCROLLING — Simulasi Pola Baca Manusia
    # ──────────────────────────────────────────────

    async def human_scroll_read(self, total_scroll_height=None):
        """
        Mensimulasikan scrolling sambil membaca:
        - Scroll pelan-pelan ke bawah
        - Sesekali berhenti (seolah membaca paragraf)
        - Kadang scroll balik sedikit ke atas (baca ulang)
        """
        if total_scroll_height is None:
            total_scroll_height = await self.page.evaluate("() => document.body.scrollHeight - window.innerHeight")

        scrolled = 0
        while scrolled < total_scroll_height:
            # Scroll ke bawah dengan jarak acak (100-350 px)
            scroll_amount = random.randint(100, 350)
            await self.page.mouse.wheel(0, scroll_amount)
            scrolled += scroll_amount

            # Jeda membaca (0.8s - 3s) — simulasi baca paragraf
            await asyncio.sleep(random.uniform(0.8, 3.0))

            # 15% chance untuk scroll balik sedikit (baca ulang)
            if random.random() < 0.15:
                back_amount = random.randint(50, 150)
                await self.page.mouse.wheel(0, -back_amount)
                scrolled -= back_amount
                await asyncio.sleep(random.uniform(0.5, 1.5))

            # 10% chance untuk berhenti lebih lama (berpikir / highlight teks)
            if random.random() < 0.10:
                await asyncio.sleep(random.uniform(2.0, 5.0))

    async def quick_scroll_read(self, total_scroll_height=None):
        """
        Mode speedrun — scroll lebih cepat tapi tetap tidak instan.
        Cocok untuk halaman yang pendek / sudah pernah dibaca.
        """
        if total_scroll_height is None:
            total_scroll_height = await self.page.evaluate("() => document.body.scrollHeight - window.innerHeight")

        scrolled = 0
        while scrolled < total_scroll_height:
            scroll_amount = random.randint(250, 500)
            await self.page.mouse.wheel(0, scroll_amount)
            scrolled += scroll_amount
            await asyncio.sleep(random.uniform(0.3, 1.0))

            # 5% chance scroll balik (lebih jarang dari mode normal)
            if random.random() < 0.05:
                await self.page.mouse.wheel(0, -random.randint(30, 80))
                await asyncio.sleep(random.uniform(0.3, 0.8))

    # ──────────────────────────────────────────────
    #  DELAY — Cognitive Reaction Time
    # ──────────────────────────────────────────────

    @staticmethod
    async def think(min_s=1.0, max_s=3.0):
        """Jeda berpikir — sebelum mengambil keputusan / klik tombol."""
        await asyncio.sleep(random.uniform(min_s, max_s))

    @staticmethod
    async def reaction():
        """Jeda reaksi cepat — melihat sesuatu muncul lalu bereaksi."""
        await asyncio.sleep(random.uniform(0.4, 1.2))
