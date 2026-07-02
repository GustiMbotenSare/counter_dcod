import asyncio
import random
from playwright.async_api import async_playwright
from playwright_stealth import Stealth

class HumanBrowser:
    def __init__(self):
        self.playwright = None
        self.browser = None
        self.context = None
        self.page = None

    async def start(self):
        self.playwright = await async_playwright().start()
        # Launch browser (headless=False agar kita bisa melihat pergerakannya)
        self.browser = await self.playwright.chromium.launch(headless=False)
        
        # Stealth plugin v2 — di-apply ke context agar semua halaman otomatis stealth
        stealth = Stealth()
        
        # Atur context agar mirip browser manusia (viewport standar, user agent spesifik)
        self.context = await self.browser.new_context(
            viewport={'width': 1366, 'height': 768},
            user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
        )
        
        # Apply stealth mode ke context untuk menghindari deteksi anti-bot
        await stealth.apply_stealth_async(self.context)
        
        self.page = await self.context.new_page()
        return self.page

    async def human_delay(self, min_ms=500, max_ms=2000):
        """Mensimulasikan jeda/waktu reaksi manusia"""
        delay = random.uniform(min_ms, max_ms) / 1000.0
        await asyncio.sleep(delay)

    async def human_type(self, selector: str, text: str):
        """Mensimulasikan gaya mengetik manusia dengan kecepatan bervariasi"""
        await self.page.click(selector)
        for char in text:
            await self.page.keyboard.press(char)
            # Delay acak antar ketikan (50ms - 150ms)
            await asyncio.sleep(random.uniform(0.05, 0.15))
        await self.human_delay(200, 500)

    async def close(self):
        if self.browser:
            await self.browser.close()
        if self.playwright:
            await self.playwright.stop()
