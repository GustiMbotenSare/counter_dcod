# 🤖 COUNTER DCOD — Project Handoff Document

> **Tanggal Terakhir Diperbarui:** 25 Mei 2026  
> **Kontributor:** GavrilaM + Antigravity AI Agent  
> **Status:** Work-in-Progress (Speedrun Mode Aktif)

---

## 📋 Deskripsi Project

**Counter DCOD** adalah bot otomasi yang dirancang untuk menyelesaikan course/kelas di platform [Dicoding](https://www.dicoding.com) secara otomatis. Bot ini mampu:

1. **Login otomatis** ke akun Dicoding
2. **Menavigasi dashboard** dan memilih course yang belum selesai
3. **Membaca materi** — scroll halaman, ekstrak konten, simpan catatan
4. **Mengerjakan quiz** — deteksi soal, pilih jawaban, submit
5. **Menangani popup** — streak popup, popup browser lain, popup AI Dicoding
6. **Menyimpan catatan** — setiap modul dicatat ke file markdown di `course_notes/`
7. **Skip modul yang sudah selesai** — deteksi checkmark di sidebar Dicoding

---

## 🏗️ Arsitektur & Struktur File

```
counter_dcod/
├── main.py                  # Entry point — orchestrator utama
├── requirements.txt         # Dependencies Python
├── .env                     # API key Gemini (JANGAN di-commit)
├── .gitignore               # Excludes venv, .env, __pycache__
├── config/
│   └── accounts.json        # Kredensial Dicoding (email, password, dashboard URL)
├── course_notes/            # Output catatan per-kelas
│   └── Belajar Back-End Pemula dengan Python/
│       ├── persetujuan_hak_cipta.md
│       ├── prasyarat_kemampuan.md
│       ├── ... (18 modul tercatat)
│       └── rangkuman_pengenalan_backend.md
├── src/
│   ├── __init__.py
│   ├── brain.py             # AI Brain — Gemini API wrapper (async)
│   ├── browser.py           # Playwright browser launcher + stealth
│   ├── humanizer.py         # Simulasi perilaku manusia (mouse, scroll, delay)
│   ├── memory.py            # Manajemen catatan/notes per kelas (RAG context)
│   ├── navigator.py         # Navigasi Dicoding (login, sidebar, modul, popup)
│   └── quiz_solver.py       # Pengerjaan quiz otomatis
└── handoff.md               # Dokumen ini
```

### Diagram Arsitektur

```
┌──────────────────────────────────────────────────────┐
│                    main.py                           │
│  (Orchestrator: login → pilih course → loop modul)   │
└──────┬───────┬──────────┬──────────┬────────────────┘
       │       │          │          │
       ▼       ▼          ▼          ▼
  ┌────────┐ ┌────────┐ ┌──────┐ ┌────────────┐
  │browser │ │navigat-│ │brain │ │quiz_solver │
  │ .py    │ │or.py   │ │ .py  │ │   .py      │
  │Stealth │ │Login   │ │Gemini│ │Auto-answer │
  │Playwright│ │Sidebar │ │ API  │ │Submit quiz │
  └───┬────┘ │Popup   │ └──┬───┘ └─────┬──────┘
      │      │Module  │    │           │
      │      └───┬────┘    │           │
      ▼          ▼         ▼           ▼
  ┌──────────────────────────────────────────┐
  │            humanizer.py                  │
  │  Bezier mouse movement, scroll patterns, │
  │  cognitive delays, reaction times        │
  └──────────────────────────────────────────┘
                     │
                     ▼
  ┌──────────────────────────────────────────┐
  │             memory.py                    │
  │  Simpan catatan → course_notes/          │
  │  RAG context untuk quiz                  │
  └──────────────────────────────────────────┘
```

---

## 🔧 Komponen Detail

### 1. `main.py` — Orchestrator

**Fungsi utama:**
- Load kredensial dari `config/accounts.json`
- Inisialisasi semua komponen (Brain, Memory, Browser, Navigator, QuizSolver)
- Login ke Dicoding jika belum
- Pilih course yang belum selesai via `pick_first_incomplete_course()`
- Loop semua modul dari sidebar:
  - **Materi**: Scroll → ekstrak konten → simpan catatan (AI summarization di-bypass dalam speedrun mode)
  - **Quiz**: Deteksi soal → jawab → submit
- Cetak laporan akhir (total modul, materi dibaca, quiz dikerjakan, dll.)

**Mode Speedrun (aktif):**
- AI summarization **dimatikan** — langsung simpan "Materi dibaca (Speedrun Bypass)"
- Cooldown antar modul minimal (1 detik)
- Navigasi timeout 15 detik (bukan 60 detik)
- Modul yang sudah selesai (completed) di-skip otomatis
- Error counter: stop setelah 3 error berturut-turut

### 2. `src/brain.py` — AI Brain (Gemini API)

**Konfigurasi:**
- Model: `gemini-2.0-flash` (1500 RPD, 15 RPM pada free tier)
- API Key dari `.env` file (`GEMINI_API_KEY`)
- **Fully async**: menggunakan `asyncio.get_event_loop().run_in_executor()` untuk menjalankan sync Gemini SDK di thread terpisah

**Fungsi:**
- `_call_with_retry(prompt, max_retries=3)` — panggil API dengan retry otomatis untuk error 429 (rate limit) dan 503 (overloaded). Menggunakan `asyncio.sleep()` (bukan `time.sleep()`) untuk menghindari crash EPIPE.
- `summarize_content(title, text)` — meringkas materi course ke markdown
- `solve_quiz(question, options, memory_context)` — jawab quiz menggunakan RAG

### 3. `src/browser.py` — Stealth Browser

- Menggunakan **Playwright** (Chromium) dengan `headless=False` (visible browser)
- **playwright-stealth** plugin untuk menghindari deteksi anti-bot
- Viewport: 1366x768
- User-Agent: Chrome 120 di Windows 10
- Fungsi: `start()`, `human_delay()`, `human_type()`, `close()`

### 4. `src/humanizer.py` — Simulasi Manusia

Modul anti-deteksi yang mensimulasikan perilaku browsing manusia:

- **Mouse Movement**: Bezier curve kubik dengan control point acak, smoothstep easing
- **Clicking**: Random position dalam bounding box elemen (bukan selalu di tengah)
- **Scrolling Normal**: Scroll 100-350px, jeda 0.8-3s, 15% chance scroll balik, 10% chance pause lama
- **Scrolling Cepat**: Scroll 250-500px, jeda 0.3-1s, 5% chance scroll balik
- **Delay Kognitif**: `think()` 1-3 detik, `reaction()` 0.4-1.2 detik

### 5. `src/navigator.py` — Navigasi Dicoding

Modul terbesar (~505 baris) yang menangani semua interaksi dengan UI Dicoding:

- **Login**: Isi email + password dengan typing delay acak, handle popup "Browser lain"
- **Popup Handling**: Dismiss popup "Simpan Hasil AI", streak belajar, popup generik
- **Dashboard**: Klik "Lanjut belajar" / "Mulai belajar", fallback ke navigasi langsung via href
- **Sidebar**: Buka sidebar modul, 2 strategi (selector-based + position-based click)
- **Module Links**: Ambil semua link tutorial dari sidebar, deteksi modul completed via checkmark indicator (`fa-check`, `completed`, `done`, `visited`)
- **Page Detection**: Deteksi tipe halaman (material vs quiz) via keyword Dicoding
- **Navigation**: Timeout 15 detik, tracking URL visited, handle locked modules
- **Content Extraction**: Ambil judul + konten dari `.tutorial-content`, `article`, `main`

### 6. `src/quiz_solver.py` — Quiz Automation

Flow quiz Dicoding yang di-automate:

1. **Klik "Mulai"** — tombol start di halaman intro quiz
2. **Extract Question** — baca soal + opsi dari radio/checkbox inputs
   - Filter: exclude input dengan `id*="problem"` dan `id*="report"` (hidden "Masalah Teknis" modal)
3. **Ask AI** — (saat ini **BYPASSED** dalam speedrun mode, langsung return `[0]` = opsi pertama)
4. **Select Answer** — klik jawaban via label atau parent label, fallback ke input langsung
5. **Next/Submit** — klik "Selanjutnya" atau "Selesaikan"
6. **Confirmation** — handle "Akhiri Ujian" confirmation page
7. **Results** — baca score, tutup modal hasil
8. **Streak Popup** — dismiss popup streak belajar

### 7. `src/memory.py` — Memory Manager

- Menyimpan catatan per modul ke file `.md` di `course_notes/<nama_kelas>/`
- Menyediakan RAG context untuk quiz: `get_all_notes()` menggabungkan semua catatan
- Prioritas: catatan kelas aktif dulu, baru semua kelas
- Context limit: 6000 karakter untuk prompt quiz

---

## 📊 Progress yang Sudah Dicapai

### Course: "Belajar Back-End Pemula dengan Python" (109 modul)

| Metrik | Jumlah |
|--------|--------|
| Total modul | 109 |
| Materi berhasil dibaca | 18 |
| Quiz dikerjakan | 1 (parsial) |
| Modul terkunci (locked) | 0 |
| Modul di-skip | 0 |

**Modul yang sudah dibaca (1-18):**
1. Persetujuan Hak Cipta
2. Prasyarat Kemampuan
3. Prasyarat Tools
4. Mekanisme Belajar
5. Forum Diskusi
6. Glosarium
7. Daftar Referensi
8. Pengantar Pengenalan Back-End
9. Berkenalan dengan Back-End
10. Hi, Server!
11. Web Server vs Web Service
12. Arsitektur Web Service
13. Menyelami Komunikasi Client-Server
14. Latihan: Melakukan HTTP Request
15. Menyelami Protokol HTTP
16. Latihan: Eksplorasi HTTP Method
17. Merancang URL dengan Baik
18. Rangkuman Pengenalan Back-End

**Modul 19 (Kuis Pengenalan Back-End):**
Bot berhasil masuk quiz, klik "Mulai", baca soal pertama, dan memilih jawaban. Namun terjadi crash karena bot salah mengklik radio button tersembunyi dari modal "Masalah Teknis" (bukan radio button quiz). Bug ini sudah di-fix dengan menambahkan CSS selector filter `:not([id*="problem"]):not([id*="report"])`.

---

## 🐛 Bug & Struggle yang Dialami

### 1. EPIPE / Broken Pipe Crash (CRITICAL — FIXED ✅)

**Gejala:** Bot crash dengan error `EPIPE` atau `BrokenPipeError` saat memanggil Gemini API.

**Root Cause:** `time.sleep()` (blocking) di dalam `_call_with_retry()` memblokir event loop Playwright. Karena Playwright berkomunikasi dengan browser via WebSocket pipe, blocking sleep menyebabkan pipe timeout → crash.

**Fix:** Migrasi seluruh `brain.py` ke async:
- `time.sleep()` → `asyncio.sleep()`
- Sync Gemini API call → `loop.run_in_executor(None, lambda: ...)` 
- Semua caller (`quiz_solver.py`, `main.py`) diubah ke `await`

### 2. Gemini API Rate Limit (CRITICAL — WORKAROUND ✅)

**Gejala:** Error `429 RESOURCE_EXHAUSTED` dari Gemini API setelah beberapa panggilan.

**Kronologi:**
- Awalnya menggunakan `gemini-2.0-flash` dengan free tier (1500 RPD, 15 RPM)
- Kuota habis setelah ~20 panggilan summarize + quiz
- Retry logic menunggu 30-60 detik per panggilan, memperlambat speedrun drastis

**Workaround (Speedrun Mode):**
- AI summarization **dimatikan total** — materi langsung ditandai "dibaca" tanpa ringkasan
- AI quiz answering **dimatikan** — langsung pilih opsi pertama (opsi A) tanpa memanggil API
- Ini mengorbankan akurasi quiz tapi memaksimalkan kecepatan

### 3. Hidden Radio Button — "Masalah Teknis" Modal (CRITICAL — FIXED ✅)

**Gejala:** Bot klik radio button yang salah saat quiz. Error: `Locator.click: Timeout 30000ms exceeded - element is not visible`. Bot mencoba klik label `for="technical-problem-radio"` yang merupakan bagian dari modal "Laporkan Masalah Teknis", bukan opsi quiz.

**Root Cause:** `_extract_question()` mengambil SEMUA `input[type="radio"]` di halaman, termasuk radio button tersembunyi di modal "Masalah Teknis". Bot lalu mencoba mengklik elemen tersembunyi ini.

**Fix:** Tambah CSS selector filter:
```python
radio_selector = 'input[type="radio"]:not([id*="problem"]):not([id*="report"])'
checkbox_selector = 'input[type="checkbox"]:not([id*="problem"]):not([id*="report"])'
```
Diterapkan di `_extract_question()` dan `_select_answer()`.

### 4. Browser Tertutup Setelah Quiz (MODERATE — UNDER INVESTIGATION ⚠️)

**Gejala:** Setelah quiz selesai, browser menutup sendiri dan bot berhenti dengan `FATAL: Browser sudah tertutup!`.

**Kemungkinan Cause:**
- Quiz error menyebabkan state tidak konsisten
- `page.is_closed()` return `True` setelah quiz error
- Modal quiz yang tidak tertutup dengan benar

### 5. Sidebar Completion Detection Tidak Selalu Akurat (MINOR ⚠️)

**Gejala:** `get_module_links()` melaporkan "0 sudah selesai" padahal beberapa modul seharusnya sudah selesai dari run sebelumnya.

**Kemungkinan Cause:** Dicoding mungkin menggunakan lazy-loading untuk status completion di sidebar, atau indicator-nya baru muncul setelah page reload. Perlu investigasi HTML sidebar lebih lanjut.

### 6. Encoding Error di Windows Terminal (MINOR — FIXED ✅)

**Fix:** Tambah di awal `main.py`:
```python
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
print = functools.partial(print, flush=True)
```

---

## 📝 Config & Credentials

### `config/accounts.json`
```json
{
  "dicoding": {
    "email": "gavrilamko@gmail.com",
    "password": "***",
    "dashboard_url": "https://www.dicoding.com/digdayabi"
  }
}
```

### `.env`
```
GEMINI_API_KEY=<your_gemini_api_key>
```

> ⚠️ **JANGAN commit `.env` atau password asli ke repo.** File `.gitignore` sudah dikonfigurasi untuk mengexclude `.env`.

---

## 🚀 Cara Menjalankan

### Prerequisites
- Python 3.11+
- Windows 10/11

### Setup
```bash
# 1. Clone repo
git clone https://github.com/GustiMbotenSare/counter_dcod.git
cd counter_dcod

# 2. Buat virtual environment
python -m venv venv
.\venv\Scripts\activate   # Windows

# 3. Install dependencies
pip install -r requirements.txt
playwright install chromium

# 4. Setup credentials
# Isi config/accounts.json dengan email & password Dicoding
# Buat file .env dan isi: GEMINI_API_KEY=<your_key>

# 5. Jalankan bot
python -u main.py
```

### Output yang Diharapkan
```
============================================================
  COUNTER DCOD - Dicoding Course Automation Bot v4 SPEEDRUN
============================================================
[System] Akun: gavrilamko@gmail.com
[System] Browser berhasil dijalankan dengan mode Stealth.
[Bot] Membuka: https://www.dicoding.com/digdayabi
[Bot] Sudah login.
[Bot] Mencari course yang belum selesai...
[Bot] SPEEDRUN MODE: 109 total, 18 sudah selesai, 91 sisa

---------------------------------------------------
[Bot] [19/109] Kuis Pengenalan Back-End
[Bot] >> QUIZ: Kuis Pengenalan Back-End
[Quiz] Memulai proses quiz...
...
```

---

## 🔮 Visi Kedepan & TODO

### Prioritas Tinggi (Harus Segera)
- [ ] **Fix browser crash setelah quiz** — investigasi kenapa browser tertutup setelah quiz error, tambahkan recovery mechanism
- [ ] **Ganti API key / upgrade tier** — API key saat ini sudah habis kuota harian. Opsi: buat key baru, atau upgrade ke paid tier Gemini
- [ ] **Re-enable AI quiz answering** — setelah punya API key yang cukup kuota, kembalikan logika AI untuk menjawab quiz agar akurasi meningkat
- [ ] **Retry quiz yang gagal** — jika quiz score < passing grade, otomatis retry

### Prioritas Sedang
- [ ] **Improve completion detection** — gunakan metode yang lebih robust untuk mendeteksi modul yang sudah selesai (misalnya cek via Dicoding API jika ada, atau cek warna/icon sidebar lebih detail)
- [ ] **Multi-course support** — setelah satu course selesai, otomatis lanjut ke course berikutnya
- [ ] **Re-enable AI summarization** — setelah kuota API cukup, aktifkan kembali ringkasan AI untuk catatan yang lebih berguna
- [ ] **Headless mode** — opsi menjalankan tanpa membuka browser window (untuk server/CI)

### Prioritas Rendah (Nice to Have)
- [ ] **Dashboard web** — tampilkan progress real-time via web interface
- [ ] **Telegram notifikasi** — kirim notif saat course selesai atau ada error
- [ ] **Multi-account support** — jalankan bot untuk beberapa akun secara paralel
- [ ] **Exam retry strategy** — jika gagal quiz, coba jawab berbeda di retry berikutnya
- [ ] **Better RAG** — gunakan embedding/vector search alih-alih plain text concat untuk konteks quiz

---

## ⚡ Mode Speedrun — Penjelasan Detail

Mode speedrun diaktifkan karena **deadline ketat**. Ini yang berubah dibanding mode normal:

| Aspek | Mode Normal | Mode Speedrun |
|-------|-------------|---------------|
| AI Summarization | Gemini meringkas tiap modul | **SKIP** — simpan dummy text |
| AI Quiz Answer | Gemini pilih jawaban | **SKIP** — paksa pilih opsi A |
| Navigasi Timeout | 60 detik | **15 detik** |
| Cooldown antar modul | 2-5 detik | **1 detik** |
| Scroll behavior | Human-like (0.8-3s delay) | **Instant scroll to bottom** |
| Completed module | Tetap dibaca | **SKIP** langsung |

Untuk **mengembalikan ke mode normal**, ubah di `main.py`:
1. Uncomment AI summarization di bagian "MATERIAL MODE"
2. Di `quiz_solver.py` → `_ask_ai()`, hapus `return [0]` dan uncomment kode AI asli
3. Ubah timeout navigasi di `navigator.py` dari 15000 ke 60000

---

## 📜 Changelog Singkat

| Tanggal | Perubahan |
|---------|-----------|
| 11 Mei 2026 | Project dibuat. Arsitektur awal: brain, browser, humanizer, memory, navigator |
| 11 Mei 2026 | Implementasi login, sidebar parsing, content extraction |
| 11 Mei 2026 | Quiz solver v1 — AI-powered quiz answering |
| 11 Mei 2026 | Fix EPIPE crash — migrasi brain.py ke full async |
| 12 Mei 2026 | Speedrun mode v1 — reduce timeout, skip completed |
| 25 Mei 2026 | Speedrun mode v2 — bypass AI summarization |
| 25 Mei 2026 | Speedrun mode v3 — bypass AI quiz answering |
| 25 Mei 2026 | Fix hidden radio button bug (Masalah Teknis modal) |
| 25 Mei 2026 | CSS selector filtering untuk quiz inputs |

---

## 🤝 Catatan untuk Developer Selanjutnya

1. **Jangan hapus `humanizer.py`** — ini kunci agar bot tidak terdeteksi sebagai bot oleh Dicoding. Tanpa simulasi mouse movement dan delay, akun bisa di-ban.

2. **Perhatikan Dicoding DOM** — Dicoding sering update UI mereka. Selector CSS yang hardcoded (seperti `.tutorial-content`, `a[href*="/tutorials/"]`) bisa berubah kapan saja. Selalu verifikasi selector jika bot tiba-tiba gagal.

3. **Rate limit Gemini** — Free tier sangat terbatas. Untuk penggunaan serius, pertimbangkan:
   - Buat beberapa API key dan rotasi
   - Upgrade ke paid tier ($0.075/1M input tokens untuk Flash)
   - Atau gunakan model lokal (Ollama + Llama) untuk menghindari rate limit

4. **Browser state** — Bot menggunakan `headless=False` (browser visible). Jangan minimize atau tutup window browser saat bot berjalan, karena beberapa operasi Playwright bergantung pada elemen yang visible.

5. **Async everywhere** — Seluruh codebase sudah async. Jangan campur `time.sleep()` dengan `asyncio.sleep()`. Selalu gunakan `await asyncio.sleep()` di mana pun.

---

*Dokumen ini dibuat oleh Antigravity AI Agent sebagai handoff untuk kontributor selanjutnya.*
