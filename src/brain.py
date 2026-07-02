import os
import re
import asyncio
from google import genai
from dotenv import load_dotenv

# Load env variables dari file .env
load_dotenv()

class AIBrain:
    def __init__(self):
        api_key = os.getenv("GEMINI_API_KEY")
        if not api_key:
            raise ValueError("GEMINI_API_KEY belum diisi di file .env")
        
        # gemini-2.0-flash: 1500 RPD, 15 RPM (free tier terlonggar)
        self.client = genai.Client(api_key=api_key)
        self.model = "gemini-2.0-flash"

    async def _call_with_retry(self, prompt: str, max_retries: int = 3) -> str:
        """
        Panggil Gemini API dengan async retry.
        PENTING: Pakai asyncio.sleep agar tidak block event loop (EPIPE fix).
        """
        for attempt in range(max_retries):
            try:
                # Jalankan sync API call di thread agar tidak block event loop
                loop = asyncio.get_event_loop()
                response = await loop.run_in_executor(
                    None,
                    lambda: self.client.models.generate_content(
                        model=self.model,
                        contents=prompt
                    )
                )
                return response.text
            except Exception as e:
                error_str = str(e)
                if "429" in error_str or "RESOURCE_EXHAUSTED" in error_str:
                    match = re.search(r'retryDelay.*?(\d+)', error_str)
                    wait_time = int(match.group(1)) + 2 if match else (attempt + 1) * 15
                    print(f"[Brain] Rate limit, tunggu {wait_time}s... (attempt {attempt+1}/{max_retries})", flush=True)
                    await asyncio.sleep(wait_time)  # ASYNC sleep!
                elif "503" in error_str or "UNAVAILABLE" in error_str:
                    wait_time = (attempt + 1) * 5
                    print(f"[Brain] Gemini overloaded, retry {wait_time}s... (attempt {attempt+1}/{max_retries})", flush=True)
                    await asyncio.sleep(wait_time)
                else:
                    raise e
        raise Exception("Gemini API gagal setelah semua retry.")

    async def summarize_content(self, title: str, text_content: str) -> str:
        """Meringkas materi course."""
        prompt = f"""Kamu adalah agen AI yang sedang mengikuti course online. 
        Baca teks materi dari modul '{title}' berikut ini dan ekstrak fakta penting atau poin utama.
        Format menggunakan Markdown.
        
        Materi:
        {text_content}
        """
        return await self._call_with_retry(prompt)

    async def solve_quiz(self, question: str, options: list, memory_context: str) -> str:
        """Mengerjakan quiz menggunakan catatan materi (RAG)."""
        options_text = "\n".join([f"- {opt}" for opt in options])
        prompt = f"""Kamu sedang mengerjakan quiz berdasarkan catatan course yang kamu pelajari.
        
        Catatan Materi:
        {memory_context}
        
        Pertanyaan: {question}
        Pilihan Jawaban:
        {options_text}
        
        Berdasarkan catatan di atas, apa jawaban yang benar? 
        Jawab HANYA dengan teks opsi yang benar persis tanpa tambahan penjelasan apapun.
        """
        result = await self._call_with_retry(prompt)
        return result.strip()
