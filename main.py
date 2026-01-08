import tkinter as tk
from tkinter import messagebox
import base64
import os

from PIL import Image, ImageTk

from cryptography.fernet import Fernet
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.backends import default_backend

FILE_NAME = "secret_notes.txt"

# ================= CRYPTO =================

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
    key = generate_key(master_key, salt)
    f = Fernet(key)
    return salt + f.encrypt(text.encode())


def decrypt_text(encrypted_data: bytes, master_key: str) -> str:
    salt = encrypted_data[:16]
    encrypted = encrypted_data[16:]
    key = generate_key(master_key, salt)
    f = Fernet(key)
    return f.decrypt(encrypted).decode()


# ================= DATA =================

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


# ================= ACTIONS =================

def refresh_titles(filter_text=""):
    notes_listbox.delete(0, tk.END)
    for title in load_all_notes().keys():
        if filter_text.lower() in title.lower():
            notes_listbox.insert(tk.END, title)


def save_note():
    title = title_entry.get().strip()
    note = note_text.get("1.0", tk.END).strip()
    master_key = master_entry.get()

    if not title or not note or not master_key:
        messagebox.showwarning("Uyarı", "Tüm alanları doldur!")
        return

    notes = load_all_notes()
    notes[title] = encrypt_text(note, master_key)
    save_all_notes(notes)

    refresh_titles()
    clear_fields()
    messagebox.showinfo("Başarılı", "Not kaydedildi 🔐")


def load_note():
    master_key = master_entry.get()
    if not master_key:
        messagebox.showwarning("Uyarı", "Master key gir!")
        return

    try:
        selected = notes_listbox.curselection()
        if not selected:
            messagebox.showwarning("Uyarı", "Bir başlık seç!")
            return

        title = notes_listbox.get(selected[0])
        encrypted = load_all_notes()[title]
        decrypted = decrypt_text(encrypted, master_key)

        title_entry.delete(0, tk.END)
        title_entry.insert(0, title)

        note_text.delete("1.0", tk.END)
        note_text.insert(tk.END, decrypted)

        messagebox.showinfo("Başarılı", "Not çözüldü 🔓")

    except Exception:
        messagebox.showerror("Hata", "Master key yanlış!")


def delete_note():
    selected = notes_listbox.curselection()
    if not selected:
        return

    title = notes_listbox.get(selected[0])
    if not messagebox.askyesno("Sil", f"'{title}' silinsin mi?"):
        return

    notes = load_all_notes()
    notes.pop(title)
    save_all_notes(notes)

    refresh_titles()
    clear_fields()


def clear_fields():
    title_entry.delete(0, tk.END)
    note_text.delete("1.0", tk.END)
    master_entry.delete(0, tk.END)


def search_titles(event):
    refresh_titles(search_entry.get())


# ================= GUI =================

root = tk.Tk()
root.title("🔐 Secret Notes")
root.geometry("460x700")
root.resizable(False, False)

# ---------- IMAGE ----------
img = Image.open("top_secret.png")
img = img.resize((300, 120))   # boyutu buradan ayarlayabilirsin
top_image = ImageTk.PhotoImage(img)

img_label = tk.Label(root, image=top_image)
img_label.pack(pady=10)

# ---------- FORM ----------
tk.Label(root, text="Başlık").pack(pady=5)
title_entry = tk.Entry(root, width=52)
title_entry.pack()

tk.Label(root, text="Gizli Not").pack(pady=5)
note_text = tk.Text(root, width=52, height=8)
note_text.pack()

tk.Label(root, text="Master Key").pack(pady=5)
master_entry = tk.Entry(root, width=52, show="*")
master_entry.pack()

tk.Button(root, text="Kaydet / Güncelle", command=save_note, bg="black", fg="white").pack(pady=5)
tk.Button(root, text="Çöz (Seçili)", command=load_note).pack(pady=5)
tk.Button(root, text="Sil", command=delete_note).pack(pady=5)

tk.Label(root, text="🔍 Başlık Ara").pack(pady=5)
search_entry = tk.Entry(root, width=52)
search_entry.pack()
search_entry.bind("<KeyRelease>", search_titles)

notes_listbox = tk.Listbox(root, width=52, height=8)
notes_listbox.pack(pady=10)

refresh_titles()
root.mainloop()
