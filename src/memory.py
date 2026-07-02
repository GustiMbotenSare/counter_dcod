import os
import re


class MemoryManager:
    def __init__(self, base_dir="course_notes"):
        self.base_dir = base_dir
        self.current_course = None  # Nama kelas aktif (subfolder)
        if not os.path.exists(self.base_dir):
            os.makedirs(self.base_dir)

    def set_course(self, course_name: str):
        """
        Set nama kelas aktif. Catatan akan disimpan ke subfolder ini.
        Contoh: set_course("Belajar Back-End Pemula dengan Python")
        """
        # Bersihkan nama folder dari karakter yang tidak valid
        safe_name = re.sub(r'[<>:"/\\|?*]', '', course_name).strip()
        self.current_course = safe_name

        # Buat folder kelas jika belum ada
        course_dir = os.path.join(self.base_dir, safe_name)
        if not os.path.exists(course_dir):
            os.makedirs(course_dir)
            print(f"[Memory] Folder kelas dibuat: {course_dir}")

    def save_note(self, title: str, content: str):
        """Menyimpan materi yang dipelajari ke dalam file Markdown."""
        safe_title = "".join([c for c in title if c.isalpha() or c.isdigit() or c == ' ']).rstrip()
        safe_title = safe_title.replace(" ", "_").lower()

        # Simpan di subfolder kelas jika ada
        if self.current_course:
            target_dir = os.path.join(self.base_dir, self.current_course)
        else:
            target_dir = self.base_dir

        if not os.path.exists(target_dir):
            os.makedirs(target_dir)

        filepath = os.path.join(target_dir, f"{safe_title}.md")

        with open(filepath, "w", encoding="utf-8") as f:
            f.write(content)
        print(f"[Memory] Berhasil menyimpan catatan ke {filepath}")

    def get_all_notes(self) -> str:
        """
        Membaca semua file .md untuk digunakan sebagai konteks menjawab Quiz (RAG).
        Prioritaskan catatan dari kelas aktif, lalu semua kelas.
        """
        all_text = ""
        if not os.path.exists(self.base_dir):
            return ""

        # Fungsi helper untuk baca semua .md di sebuah folder
        def read_folder(folder_path):
            text = ""
            if not os.path.exists(folder_path):
                return ""
            for filename in sorted(os.listdir(folder_path)):
                if filename.endswith(".md"):
                    filepath = os.path.join(folder_path, filename)
                    with open(filepath, "r", encoding="utf-8") as f:
                        text += f"\n--- Modul: {filename} ---\n"
                        text += f.read()
                        text += "\n"
            return text

        # Baca catatan kelas aktif dulu (paling relevan untuk quiz)
        if self.current_course:
            course_dir = os.path.join(self.base_dir, self.current_course)
            all_text += read_folder(course_dir)

        # Jika catatan masih kosong, baca semua folder
        if not all_text:
            for item in os.listdir(self.base_dir):
                item_path = os.path.join(self.base_dir, item)
                if os.path.isdir(item_path):
                    all_text += read_folder(item_path)
                elif item.endswith(".md"):
                    # File .md di root (legacy)
                    with open(item_path, "r", encoding="utf-8") as f:
                        all_text += f"\n--- Modul: {item} ---\n"
                        all_text += f.read()
                        all_text += "\n"

        return all_text
