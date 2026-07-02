import asyncio
import json
import os
import sys
import functools

# Fix encoding + force flush untuk Windows terminal & background tasks
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
print = functools.partial(print, flush=True)

from src.browser import HumanBrowser
from src.brain import AIBrain
from src.memory import MemoryManager
from src.humanizer import Humanizer
from src.navigator import DicodingNavigator
from src.quiz_solver import QuizSolver


def load_account():
    """Membaca kredensial dari file config/accounts.json."""
    config_path = os.path.join(os.path.dirname(__file__), "config", "accounts.json")
    with open(config_path, "r", encoding="utf-8") as f:
        data = json.load(f)
    return data["dicoding"]


async def main():
    print("=" * 60)
    print("  COUNTER DCOD - Dicoding Course Automation Bot v4 SPEEDRUN")
    print("=" * 60)

    # -- 1. Load Config & Init --
    account = load_account()
    print(f"[System] Akun: {account['email']}")

    try:
        brain = AIBrain()
    except ValueError as e:
        print(f"[Error] {e}")
        return

    memory = MemoryManager()
    bot_browser = HumanBrowser()

    # -- 2. Start Browser --
    page = await bot_browser.start()
    humanizer = Humanizer(page)
    nav = DicodingNavigator(page, humanizer)
    quiz = QuizSolver(page, humanizer, brain, memory)
    print("[System] Browser berhasil dijalankan dengan mode Stealth.")

    # Helper: cek apakah browser masih hidup
    def is_browser_alive():
        try:
            return not page.is_closed()
        except Exception:
            return False

    try:
        # -- 3. Akses dashboard --
        dashboard_url = account["dashboard_url"]
        print(f"[Bot] Membuka: {dashboard_url}")
        await page.goto(dashboard_url, wait_until="domcontentloaded", timeout=60000)
        try:
            await page.wait_for_load_state("networkidle", timeout=10000)
        except Exception:
            pass
        await asyncio.sleep(2)

        # -- 4. Login jika perlu --
        if "/login" in page.url:
            print("[Bot] Belum login, memulai proses login...")
            await nav.login(account["email"], account["password"])
            print("[Bot] Kembali ke dashboard...")
            await page.goto(dashboard_url, wait_until="domcontentloaded", timeout=60000)
            try:
                await page.wait_for_load_state("networkidle", timeout=10000)
            except Exception:
                pass
        else:
            print("[Bot] Sudah login.")

        await nav.handle_browser_popup()

        # -- 5. Pilih course yang belum selesai --
        print("[Bot] Mencari course yang belum selesai...")
        course_found = await nav.pick_first_incomplete_course()
        if not course_found:
            print("[Bot] Semua course sudah selesai!")
            return

        print(f"[Bot] Sekarang di: {page.url}")

        # -- 6. Deteksi nama kelas --
        course_name = await nav.get_course_name()
        print(f"[Bot] Kelas: {course_name}")
        memory.set_course(course_name)

        await nav.dismiss_any_popup()

        # -- 7. Ambil daftar modul --
        modules = await nav.get_module_links()
        if not modules:
            print("[Bot] Tidak ada modul ditemukan.")
            return

        # Hitung modul yang sudah selesai
        pre_completed = sum(1 for m in modules if m.get("completed", False))
        remaining = len(modules) - pre_completed

        # -- 8. SPEEDRUN LOOP --
        print(f"\n[Bot] SPEEDRUN MODE: {len(modules)} total, {pre_completed} sudah selesai, {remaining} sisa")
        completed = 0
        quizzes_done = 0
        skipped = 0
        already_done = 0
        consecutive_errors = 0
        MAX_CONSECUTIVE_ERRORS = 3

        for idx, module in enumerate(modules):
            # Cek browser masih hidup
            if not is_browser_alive():
                print("[Bot] FATAL: Browser sudah tertutup! Berhenti.")
                break

            # Stop jika terlalu banyak error berturut-turut
            if consecutive_errors >= MAX_CONSECUTIVE_ERRORS:
                print(f"[Bot] FATAL: {MAX_CONSECUTIVE_ERRORS}x error berturut. Berhenti.")
                break

            # Skip modul yang sudah selesai di Dicoding
            if module.get("completed", False):
                already_done += 1
                continue

            print(f"\n{'---' * 17}")
            print(f"[Bot] [{idx+1}/{len(modules)}] {module['title']}")

            # Navigasi ke modul
            nav_result = await nav.navigate_to_module(module["url"])

            if nav_result == "skipped":
                print(f"[Bot] >> Skip (sudah dikunjungi)")
                skipped += 1
                consecutive_errors = 0
                continue

            if nav_result == "locked":
                print(f"[Bot] >> TERKUNCI")
                skipped += 1
                consecutive_errors = 0
                continue

            if nav_result == "error":
                print(f"[Bot] >> Error navigasi")
                skipped += 1
                consecutive_errors += 1
                continue

            # Reset error counter setelah navigasi sukses
            consecutive_errors = 0

            # Deteksi tipe halaman
            page_type = await nav.detect_page_type()

            if page_type == "quiz":
                # ══ QUIZ MODE ══
                print(f"[Bot] >> QUIZ: {module['title']}")
                quiz_success = await quiz.solve_quiz()
                if quiz_success:
                    quizzes_done += 1
                    print(f"[Bot] >> Quiz selesai!")
                else:
                    print(f"[Bot] >> Quiz gagal/skip")
                    skipped += 1
            else:
                # ══ MATERIAL MODE: Speedrun baca & rangkum ══
                print(f"[Bot] >> Membaca materi...")
                # Speedrun scroll — cepat saja
                try:
                    await page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
                    await asyncio.sleep(0.5)
                except Exception:
                    pass

                page_data = await nav.extract_page_content()
                content = page_data["content"]

                if content and len(content) > 100:
                    print(f"[Bot] >> Skip ringkas AI (Speedrun).")
                    summary = "Materi dibaca (Speedrun Bypass)."
                    memory.save_note(module["title"], summary)
                    completed += 1
                else:
                    print(f"[Bot] >> Konten pendek/kosong, skip.")
                    skipped += 1

            # Speedrun cooldown minimal
            await asyncio.sleep(1)

        # -- 9. Laporan Akhir --
        print(f"\n{'=' * 60}")
        print(f"  LAPORAN COURSE BOT - SPEEDRUN")
        print(f"{'=' * 60}")
        print(f"  Total modul        : {len(modules)}")
        print(f"  Materi dibaca      : {completed}")
        print(f"  Quiz dikerjakan    : {quizzes_done}")
        print(f"  Sudah selesai      : {already_done}")
        print(f"  Di-skip/locked     : {skipped}")
        print(f"  Catatan tersimpan  : course_notes/{course_name}/")
        print(f"{'=' * 60}")

    except Exception as e:
        print(f"[Error saat automasi]: {e}")
        import traceback
        traceback.print_exc()

    finally:
        print("[System] Menutup browser dalam 5 detik...")
        await asyncio.sleep(5)
        await bot_browser.close()


if __name__ == "__main__":
    asyncio.run(main())
