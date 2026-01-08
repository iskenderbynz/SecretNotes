import customtkinter as ctk
from tkinter import messagebox
import base64
import os

from PIL import Image
from cryptography.fernet import Fernet
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.backends import default_backend

# Modern tema ayarları
ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")

FILE_NAME = "secret_notes.txt"


def generate_key(master_key: str, salt: bytes) -> bytes:
    kdf = PBKDF2HMAC(
        algorithm=hashes.SHA256(),
        length=32,
        salt=salt,
        iterations=100_000,
        backend=default_backend()
    )
    return base64.urlsafe_b64encode(kdf.derive(master_key.encode()))


def encrypt_text(text: str, master_key: str) -> bytes:
    salt = os.urandom(16)
    f = Fernet(generate_key(master_key, salt))
    return salt + f.encrypt(text.encode())


def decrypt_text(encrypted_data: bytes, master_key: str) -> str:
    salt = encrypted_data[:16]
    encrypted = encrypted_data[16:]
    f = Fernet(generate_key(master_key, salt))
    return f.decrypt(encrypted).decode()


def load_all_notes():
    notes = {}
    if not os.path.exists(FILE_NAME):
        return notes

    with open(FILE_NAME, "rb") as f:
        blocks = f.read().split(b"---\n")

    for block in blocks:
        if not block.strip():
            continue
        title, encrypted = block.split(b"\n", 1)
        notes[title.decode()] = encrypted

    return notes


def save_all_notes(notes: dict):
    with open(FILE_NAME, "wb") as f:
        for title, encrypted in notes.items():
            f.write(title.encode() + b"\n")
            f.write(encrypted + b"\n")
            f.write(b"---\n")


class ModernSecretNotes(ctk.CTk):
    def __init__(self):
        super().__init__()

        self.title("🔐 Secret Notes")
        self.geometry("700x600")
        self.resizable(False, False)

        # Ana container
        self.main_container = ctk.CTkFrame(self, fg_color="transparent")
        self.main_container.pack(fill="both", expand=True, padx=20, pady=20)

        # Header
        self.create_header()

        # Liste görünümü
        self.list_frame = ctk.CTkFrame(self.main_container, fg_color="transparent")
        self.create_list_view()

        # Editör görünümü
        self.editor_frame = ctk.CTkFrame(self.main_container, fg_color="transparent")
        self.create_editor_view()

        # Başlangıçta liste görünümünü göster
        self.show_list()

    def create_header(self):
        header_frame = ctk.CTkFrame(self.main_container, height=80, fg_color=("#E3F2FD", "#1a1a2e"))
        header_frame.pack(fill="x", pady=(0, 20))
        header_frame.pack_propagate(False)

        # İkon ve başlık
        title_label = ctk.CTkLabel(
            header_frame,
            text="🔐 Secret Notes",
            font=ctk.CTkFont(size=32, weight="bold"),
            text_color=("#1976D2", "#64B5F6")
        )
        title_label.pack(pady=15)

        subtitle_label = ctk.CTkLabel(
            header_frame,
            text="Notlarınızı güvenle saklayın",
            font=ctk.CTkFont(size=12),
            text_color=("gray50", "gray70")
        )
        subtitle_label.pack()

    def create_list_view(self):
        # Arama kutusu
        search_frame = ctk.CTkFrame(self.list_frame, fg_color="transparent")
        search_frame.pack(fill="x", pady=(0, 15))

        self.search_entry = ctk.CTkEntry(
            search_frame,
            placeholder_text="🔍 Not ara...",
            height=40,
            font=ctk.CTkFont(size=14),
            border_width=2
        )
        self.search_entry.pack(fill="x", padx=2)
        self.search_entry.bind("<KeyRelease>", self.search_titles)

        # Notlar listesi için scrollable frame
        self.notes_scroll = ctk.CTkScrollableFrame(
            self.list_frame,
            height=300,
            fg_color=("#F5F5F5", "#2b2b2b"),
            border_width=2,
            border_color=("#E0E0E0", "#404040")
        )
        self.notes_scroll.pack(fill="both", expand=True, pady=(0, 15))

        # Butonlar
        btn_frame = ctk.CTkFrame(self.list_frame, fg_color="transparent")
        btn_frame.pack(fill="x")

        btn_width = 155

        ctk.CTkButton(
            btn_frame,
            text="➕ Yeni Not",
            command=self.new_note,
            height=40,
            width=btn_width,
            font=ctk.CTkFont(size=13, weight="bold"),
            fg_color=("#4CAF50", "#2E7D32"),
            hover_color=("#45A049", "#1B5E20")
        ).grid(row=0, column=0, padx=5, pady=2)

        ctk.CTkButton(
            btn_frame,
            text="✏️ Düzenle",
            command=lambda: self.view_note(editable=True),
            height=40,
            width=btn_width,
            font=ctk.CTkFont(size=13, weight="bold"),
            fg_color=("#2196F3", "#1976D2"),
            hover_color=("#1E88E5", "#1565C0")
        ).grid(row=0, column=1, padx=5, pady=2)

        ctk.CTkButton(
            btn_frame,
            text="👁️ Görüntüle",
            command=lambda: self.view_note(editable=False),
            height=40,
            width=btn_width,
            font=ctk.CTkFont(size=13, weight="bold"),
            fg_color=("#FF9800", "#F57C00"),
            hover_color=("#FB8C00", "#E65100")
        ).grid(row=0, column=2, padx=5, pady=2)

        ctk.CTkButton(
            btn_frame,
            text="🗑️ Sil",
            command=self.delete_note,
            height=40,
            width=btn_width,
            font=ctk.CTkFont(size=13, weight="bold"),
            fg_color=("#F44336", "#D32F2F"),
            hover_color=("#E53935", "#C62828")
        ).grid(row=0, column=3, padx=5, pady=2)

    def create_editor_view(self):
        # Başlık
        title_label = ctk.CTkLabel(
            self.editor_frame,
            text="📝 Başlık",
            font=ctk.CTkFont(size=14, weight="bold")
        )
        title_label.pack(anchor="w", pady=(0, 5))

        self.title_entry = ctk.CTkEntry(
            self.editor_frame,
            height=40,
            font=ctk.CTkFont(size=14),
            border_width=2
        )
        self.title_entry.pack(fill="x", pady=(0, 20))

        # Not içeriği
        note_label = ctk.CTkLabel(
            self.editor_frame,
            text="📄 Not İçeriği",
            font=ctk.CTkFont(size=14, weight="bold")
        )
        note_label.pack(anchor="w", pady=(0, 5))

        self.note_text = ctk.CTkTextbox(
            self.editor_frame,
            height=280,
            font=ctk.CTkFont(size=13),
            border_width=2,
            wrap="word"
        )
        self.note_text.pack(fill="both", expand=True, pady=(0, 20))

        # Butonlar
        btn_frame = ctk.CTkFrame(self.editor_frame, fg_color="transparent")
        btn_frame.pack(fill="x")

        ctk.CTkButton(
            btn_frame,
            text="💾 Kaydet",
            command=self.save_note,
            height=45,
            font=ctk.CTkFont(size=14, weight="bold"),
            fg_color=("#4CAF50", "#2E7D32"),
            hover_color=("#45A049", "#1B5E20")
        ).pack(side="left", expand=True, fill="x", padx=(0, 5))

        ctk.CTkButton(
            btn_frame,
            text="⬅ Geri",
            command=self.show_list,
            height=45,
            font=ctk.CTkFont(size=14, weight="bold"),
            fg_color=("#9E9E9E", "#616161"),
            hover_color=("#757575", "#424242")
        ).pack(side="left", expand=True, fill="x", padx=(5, 0))

    def show_list(self):
        self.editor_frame.pack_forget()
        self.list_frame.pack(fill="both", expand=True)
        self.refresh_titles()

    def show_editor(self, title="", content="", editable=True):
        self.list_frame.pack_forget()
        self.editor_frame.pack(fill="both", expand=True)

        self.title_entry.delete(0, "end")
        self.title_entry.insert(0, title)

        self.note_text.delete("1.0", "end")
        self.note_text.insert("1.0", content)

        if not editable:
            self.title_entry.configure(state="disabled")
            self.note_text.configure(state="disabled")
        else:
            self.title_entry.configure(state="normal")
            self.note_text.configure(state="normal")

    def refresh_titles(self, filter_text=""):
        # Önceki butonları temizle
        for widget in self.notes_scroll.winfo_children():
            widget.destroy()

        notes = load_all_notes()
        self.current_notes = {}
        self.note_buttons = {}
        self.selected_note = None

        for title in notes.keys():
            if filter_text.lower() in title.lower():
                self.current_notes[title] = notes[title]

                # Her not için modern bir buton
                note_btn = ctk.CTkButton(
                    self.notes_scroll,
                    text=f"📌 {title}",
                    height=45,
                    font=ctk.CTkFont(size=13),
                    anchor="w",
                    fg_color=("#FFFFFF", "#333333"),
                    text_color=("#212121", "#E0E0E0"),
                    hover_color=("#E3F2FD", "#424242"),
                    border_width=1,
                    border_color=("#E0E0E0", "#404040")
                )
                note_btn.configure(command=lambda t=title, b=note_btn: self.select_note(t, b))
                note_btn.pack(fill="x", pady=3, padx=2)
                self.note_buttons[title] = note_btn

        if not self.current_notes:
            no_notes_label = ctk.CTkLabel(
                self.notes_scroll,
                text="📭 Henüz not eklenmemiş",
                font=ctk.CTkFont(size=14),
                text_color="gray"
            )
            no_notes_label.pack(pady=40)

    def select_note(self, title, button):
        # Önceki seçimi temizle
        if hasattr(self, 'selected_note') and self.selected_note in self.note_buttons:
            old_btn = self.note_buttons[self.selected_note]
            old_btn.configure(
                fg_color=("#FFFFFF", "#333333"),
                border_color=("#E0E0E0", "#404040"),
                border_width=1
            )

        # Yeni seçimi işaretle
        self.selected_note = title
        button.configure(
            fg_color=("#BBDEFB", "#1E3A5F"),
            border_color=("#2196F3", "#1976D2"),
            border_width=2
        )

    def search_titles(self, event):
        self.refresh_titles(self.search_entry.get())

    def new_note(self):
        self.show_editor()

    def view_note(self, editable=False):
        if not hasattr(self, 'selected_note') or self.selected_note is None:
            messagebox.showwarning("⚠️ Uyarı", "Lütfen listeden bir not seçin!")
            return

        master_key = self.ask_master_key()
        if not master_key:
            return

        encrypted = self.current_notes[self.selected_note]

        try:
            decrypted = decrypt_text(encrypted, master_key)
            self.show_editor(self.selected_note, decrypted, editable)
        except Exception:
            messagebox.showerror("❌ Hata", "Master key yanlış!")

    def save_note(self):
        title = self.title_entry.get().strip()
        note = self.note_text.get("1.0", "end").strip()

        if not title:
            messagebox.showwarning("Uyarı", "Lütfen bir başlık girin")
            return

        master_key = self.ask_master_key()
        if not master_key:
            return

        notes = load_all_notes()
        notes[title] = encrypt_text(note, master_key)
        save_all_notes(notes)

        messagebox.showinfo("Başarılı", "Not kaydedildi!")
        self.show_list()

    def delete_note(self):
        if not hasattr(self, 'selected_note') or self.selected_note is None:
            messagebox.showwarning("⚠️ Uyarı", "Lütfen listeden bir not seçin!")
            return

        if not messagebox.askyesno("🗑️ Sil", f"'{self.selected_note}' silinsin mi?"):
            return

        notes = load_all_notes()
        notes.pop(self.selected_note)
        save_all_notes(notes)
        self.selected_note = None
        self.refresh_titles()
        messagebox.showinfo("✅ Başarılı", "Not silindi!")

    def ask_master_key(self):
        dialog = ctk.CTkInputDialog(
            text="Master Key giriniz:",
            title="🔐 Güvenlik"
        )
        return dialog.get_input()


if __name__ == "__main__":
    app = ModernSecretNotes()
    app.mainloop()