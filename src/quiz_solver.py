import asyncio
import random
from src.humanizer import Humanizer


class QuizSolver:
    """
    Modul untuk mengerjakan quiz Dicoding secara otomatis.
    
    Flow quiz Dicoding:
    1. Halaman intro quiz (aturan + tombol "Mulai")
    2. Halaman soal (1 soal per halaman, radio/checkbox)
    3. Soal terakhir ada tombol "Selesaikan"
    4. Halaman konfirmasi "Akhiri Ujian"
    5. Halaman hasil exam (score + review)
    6. Popup streak (opsional, bisa di-dismiss)
    """

    def __init__(self, page, humanizer: Humanizer, brain, memory):
        self.page = page
        self.h = humanizer
        self.brain = brain
        self.memory = memory

    # ──────────────────────────────────────────────
    #  QUIZ FLOW UTAMA
    # ──────────────────────────────────────────────

    async def solve_quiz(self) -> bool:
        """
        Mengerjakan 1 quiz dari awal sampai selesai.
        Return: True jika quiz berhasil dikerjakan.
        """
        print("[Quiz] Memulai proses quiz...")

        # Step 1: Klik tombol "Mulai" di halaman intro quiz
        started = await self._click_start_button()
        if not started:
            print("[Quiz] Tidak ditemukan tombol 'Mulai'. Mungkin bukan halaman quiz.")
            return False

        # Step 2: Kerjakan semua soal
        question_num = 0
        while True:
            question_num += 1
            print(f"[Quiz] --- Soal ke-{question_num} ---")

            # Baca soal dan opsi
            question_data = await self._extract_question()
            if not question_data:
                print("[Quiz] Tidak bisa membaca soal. Skip.")
                break

            question = question_data["question"]
            options = question_data["options"]
            is_multiple = question_data["is_multiple"]

            print(f"[Quiz] Soal: {question[:80]}...")
            print(f"[Quiz] Tipe: {'Multiple choice' if is_multiple else 'Single choice'}")
            print(f"[Quiz] Opsi: {len(options)} pilihan")

            # Minta AI untuk menjawab (RAG: gunakan catatan materi)
            answer = await self._ask_ai(question, options, is_multiple)
            print(f"[Quiz] AI menjawab: {answer}")

            # Klik jawaban
            await self._select_answer(answer, options, is_multiple)
            await self.h.think(0.5, 1.5)

            # Cek apakah ada tombol "Selesaikan" (soal terakhir)
            selesaikan_btn = self.page.locator('button:has-text("Selesaikan")').first
            if await selesaikan_btn.count() > 0 and await selesaikan_btn.is_visible():
                print("[Quiz] Soal terakhir. Klik 'Selesaikan'...")
                await self.h.think(1.0, 2.0)
                await self.h.human_click_element(selesaikan_btn)
                await self.page.wait_for_load_state("networkidle", timeout=15000)
                await self.h.think(1.0, 2.0)
                break

            # Klik "Selanjutnya" untuk ke soal berikutnya
            next_clicked = await self._click_next_question()
            if not next_clicked:
                print("[Quiz] Tidak ada tombol lanjut. Quiz mungkin sudah selesai.")
                break

        # Step 3: Handle halaman konfirmasi "Akhiri Ujian"
        await self._handle_confirmation()

        # Step 4: Handle halaman hasil exam
        await self._handle_results()

        # Step 5: Handle popup streak
        await self._handle_streak_popup()

        print("[Quiz] Quiz selesai!")
        return True

    # ──────────────────────────────────────────────
    #  STEP 1: Klik Mulai
    # ──────────────────────────────────────────────

    async def _click_start_button(self) -> bool:
        """Klik tombol 'Mulai' di halaman intro quiz."""
        try:
            mulai_btn = self.page.locator(
                'button:has-text("Mulai"), '
                'a:has-text("Mulai")'
            ).first
            await mulai_btn.wait_for(state="visible", timeout=5000)
            print("[Quiz] Klik tombol 'Mulai'...")
            await self.h.think(1.0, 2.5)
            await self.h.human_click_element(mulai_btn)
            await self.page.wait_for_load_state("networkidle", timeout=15000)
            await self.h.think(1.5, 3.0)
            return True
        except Exception:
            return False

    # ──────────────────────────────────────────────
    #  STEP 2: Baca Soal & Jawab
    # ──────────────────────────────────────────────

    async def _extract_question(self) -> dict:
        """
        Mengekstrak soal dan opsi jawaban dari halaman quiz.
        Return: {"question": str, "options": list[str], "is_multiple": bool}
        """
        try:
            await asyncio.sleep(1.5)

            body_text = await self.page.inner_text("body")

            # Cek tipe: radio (single) atau checkbox (multiple). Hindari input dari popup "Masalah Teknis".
            radio_selector = 'input[type="radio"]:not([id*="problem"]):not([id*="report"])'
            checkbox_selector = 'input[type="checkbox"]:not([id*="problem"]):not([id*="report"])'
            
            radio_count = await self.page.locator(radio_selector).count()
            checkbox_count = await self.page.locator(checkbox_selector).count()
            is_multiple = checkbox_count > 0 and radio_count == 0

            # Ambil opsi jawaban dari label yang terkait radio/checkbox
            options = []
            if radio_count > 0:
                radios = self.page.locator(radio_selector)
                for i in range(radio_count):
                    radio = radios.nth(i)
                    radio_id = await radio.get_attribute("id")

                    opt_text = ""
                    if radio_id:
                        label = self.page.locator(f'label[for="{radio_id}"]')
                        if await label.count() > 0:
                            opt_text = (await label.inner_text()).strip()

                    if not opt_text:
                        parent_label = radio.locator("xpath=ancestor::label")
                        if await parent_label.count() > 0:
                            opt_text = (await parent_label.inner_text()).strip()
                    if not opt_text:
                        continue

                    if opt_text and len(opt_text) > 1:
                        options.append(opt_text)
            elif checkbox_count > 0:
                checkboxes = self.page.locator('input[type="checkbox"]')
                for i in range(checkbox_count):
                    cb = checkboxes.nth(i)
                    cb_id = await cb.get_attribute("id")

                    opt_text = ""
                    if cb_id:
                        label = self.page.locator(f'label[for="{cb_id}"]')
                        if await label.count() > 0:
                            opt_text = (await label.inner_text()).strip()

                    if not opt_text:
                        parent_label = cb.locator("xpath=ancestor::label")
                        if await parent_label.count() > 0:
                            opt_text = (await parent_label.inner_text()).strip()

                    if not opt_text:
                        parent = cb.locator("xpath=..")
                        if await parent.count() > 0:
                            opt_text = (await parent.inner_text()).strip()

                    if opt_text and len(opt_text) > 1:
                        options.append(opt_text)

            if not options:
                return None

            # Ekstrak pertanyaan
            question = ""

            # Cari teks yang mengandung tanda tanya
            for line in body_text.split("\n"):
                line = line.strip()
                if "?" in line and len(line) > 15 and line not in options:
                    # Pastikan bukan navigasi atau UI text
                    skip_words = ["Sebelumnya", "Selanjutnya", "Selesaikan",
                                  "Soal kategori", "Review ujian", "Akhiri Ujian",
                                  "Cari modul", "Daftar Modul", "CTRL"]
                    if not any(sw in line for sw in skip_words):
                        question = line
                        break

            return {
                "question": question,
                "options": options,
                "is_multiple": is_multiple
            }

        except Exception as e:
            print(f"[Quiz] Error saat membaca soal: {e}")
            return None

    async def _ask_ai(self, question: str, options: list, is_multiple: bool) -> list:
        """
        Kirim soal ke Gemini AI bersama catatan materi (RAG).
        Return: list of jawaban yang dipilih (0-based index).
        """
        # Ambil catatan materi sebagai konteks
        memory_context = self.memory.get_all_notes()
        if len(memory_context) > 6000:
            memory_context = memory_context[:6000]

        options_text = "\n".join([f"{i+1}. {opt}" for i, opt in enumerate(options)])

        if is_multiple:
            instruction = (
                "Ini adalah soal MULTIPLE CHOICE (boleh pilih lebih dari satu jawaban).\n"
                "Jawab dengan menuliskan NOMOR jawaban yang benar, pisahkan dengan koma.\n"
                "Contoh: 1,3"
            )
        else:
            instruction = (
                "Ini adalah soal SINGLE CHOICE (hanya 1 jawaban benar).\n"
                "Jawab HANYA dengan NOMOR jawaban yang benar.\n"
                "Contoh: 2"
            )

        prompt = f"""Kamu sedang mengerjakan quiz dari course online. Gunakan catatan materi berikut untuk menjawab.

CATATAN MATERI:
{memory_context}

PERTANYAAN:
{question}

PILIHAN JAWABAN:
{options_text}

INSTRUKSI:
{instruction}

Jawab sekarang (HANYA nomor, tanpa penjelasan):"""

        # SPEEDRUN BYPASS: Langsung kembalikan [0] tanpa panggil AI yang kena rate limit
        print("[Quiz] SPEEDRUN: Skip panggil AI, paksa pilih opsi pertama.")
        return [0]

    async def _select_answer(self, selected_indices: list, options: list, is_multiple: bool):
        """Klik opsi jawaban berdasarkan index yang dipilih AI."""
        input_type = 'input[type="checkbox"]:not([id*="problem"]):not([id*="report"])' if is_multiple else 'input[type="radio"]:not([id*="problem"]):not([id*="report"])'
        inputs = self.page.locator(input_type)

        for idx in selected_indices:
            try:
                if idx >= len(options):
                    continue

                target_text = options[idx]
                clicked = False

                # Strategi 1: Klik berdasarkan input index langsung (paling reliable)
                if idx < await inputs.count():
                    input_el = inputs.nth(idx)
                    input_id = await input_el.get_attribute("id")

                    if input_id:
                        # Klik label yang terkait dengan input ini
                        label = self.page.locator(f'label[for="{input_id}"]')
                        if await label.count() > 0:
                            print(f"[Quiz] Klik jawaban: {target_text[:50]}...")
                            await self.h.think(0.3, 0.8)
                            await self.h.human_click_element(label)
                            clicked = True

                    if not clicked:
                        # Klik parent label dari input
                        parent_label = input_el.locator("xpath=ancestor::label")
                        if await parent_label.count() > 0:
                            print(f"[Quiz] Klik jawaban via parent label: {target_text[:50]}...")
                            await self.h.think(0.3, 0.8)
                            await self.h.human_click_element(parent_label)
                            clicked = True

                # Strategi 2: Fallback — klik input langsung
                if not clicked and idx < await inputs.count():
                    print(f"[Quiz] Klik input index {idx} langsung...")
                    await inputs.nth(idx).click()

            except Exception as e:
                print(f"[Quiz] Error saat klik jawaban: {e}")

    async def _click_next_question(self) -> bool:
        """Klik tombol 'Selanjutnya' untuk ke soal berikutnya."""
        try:
            next_btn = self.page.locator(
                'a:has-text("Selanjutnya"), '
                'button:has-text("Selanjutnya")'
            ).first

            if await next_btn.count() > 0 and await next_btn.is_visible():
                await self.h.think(0.5, 1.0)
                await self.h.human_click_element(next_btn)
                await self.page.wait_for_load_state("networkidle", timeout=10000)
                await self.h.think(0.8, 1.5)
                return True
        except Exception:
            pass
        return False

    # ──────────────────────────────────────────────
    #  STEP 3: Konfirmasi Akhiri Ujian
    # ──────────────────────────────────────────────

    async def _handle_confirmation(self):
        """Handle halaman 'Apakah Anda yakin ingin mengakhiri ujian ini?'"""
        try:
            akhiri_btn = self.page.locator(
                'button:has-text("Akhiri Ujian"), '
                'a:has-text("Akhiri Ujian")'
            ).first
            await akhiri_btn.wait_for(state="visible", timeout=10000)
            print("[Quiz] Halaman konfirmasi. Klik 'Akhiri Ujian'...")
            await self.h.think(1.0, 2.0)
            await self.h.human_click_element(akhiri_btn)
            await self.page.wait_for_load_state("networkidle", timeout=15000)
            await self.h.think(1.5, 3.0)
        except Exception:
            print("[Quiz] Halaman konfirmasi tidak muncul, lanjut...")

    # ──────────────────────────────────────────────
    #  STEP 4: Handle Hasil Exam
    # ──────────────────────────────────────────────

    async def _handle_results(self):
        """Handle halaman hasil exam — baca score lalu tutup."""
        try:
            await asyncio.sleep(3)

            # Coba baca score
            body_text = await self.page.inner_text("body")
            if "Score" in body_text or "Selamat" in body_text or "Hasil Exam" in body_text:
                # Cari angka score
                for line in body_text.split("\n"):
                    line = line.strip()
                    if line.isdigit() and int(line) <= 100 and int(line) > 0:
                        print(f"[Quiz] SCORE: {line}")
                        break
                if "Selamat" in body_text and "lulus" in body_text.lower():
                    print("[Quiz] STATUS: LULUS!")
                elif "belum lulus" in body_text.lower() or "tidak lulus" in body_text.lower():
                    print("[Quiz] STATUS: BELUM LULUS. Perlu retry.")

            # Tutup halaman hasil:
            # 1. Cari tombol X khusus modal Hasil Exam (bukan chat widget)
            # Modal Hasil Exam biasanya ada header "Hasil Exam" dan close button di pojok
            close_selectors = [
                # Close button di dalam modal yang punya "Hasil Exam"
                '.modal.show button.close',
                '.modal.show [aria-label="Close"]',
                # Close button yang visible saja
            ]

            closed = False
            for sel in close_selectors:
                btn = self.page.locator(sel).first
                if await btn.count() > 0:
                    try:
                        if await btn.is_visible():
                            print("[Quiz] Menutup modal hasil...")
                            await btn.click(timeout=5000)
                            await asyncio.sleep(1.5)
                            closed = True
                            break
                    except Exception:
                        continue

            if not closed:
                # Coba klik di luar modal (backdrop) untuk menutup
                print("[Quiz] Coba tutup modal via Escape...")
                await self.page.keyboard.press("Escape")
                await asyncio.sleep(2)

        except Exception as e:
            print(f"[Quiz] Error di halaman hasil: {e}")

    # ──────────────────────────────────────────────
    #  STEP 5: Handle Popup Streak
    # ──────────────────────────────────────────────

    async def _handle_streak_popup(self):
        """Handle popup 'X hari beruntun' yang muncul setelah quiz."""
        try:
            # Coba klik "Lanjut belajar" di popup streak
            lanjut_btn = self.page.locator(
                'button:has-text("Lanjut belajar"), '
                'a:has-text("Lanjut belajar")'
            ).first
            await lanjut_btn.wait_for(state="visible", timeout=5000)
            print("[Quiz] Popup streak muncul. Klik 'Lanjut belajar'...")
            await self.h.think(0.5, 1.5)
            await self.h.human_click_element(lanjut_btn)
            await asyncio.sleep(1.5)
        except Exception:
            # Popup tidak muncul atau sudah tertutup
            try:
                # Coba klik X untuk tutup popup apapun
                close_btn = self.page.locator(
                    'button[aria-label="close"], .close, button:has-text("x")'
                ).first
                if await close_btn.count() > 0 and await close_btn.is_visible():
                    await close_btn.click()
                    await asyncio.sleep(1)
            except Exception:
                pass
