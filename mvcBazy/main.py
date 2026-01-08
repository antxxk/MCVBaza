import tkinter as tk
from tkinter import messagebox
import sqlite3
import threading
import queue
import time
from datetime import datetime


class MaintenanceModel:
    def __init__(self):
        self.db_name = "maintenance.db"
        self._create_table()

    def _create_table(self):
        with sqlite3.connect(self.db_name) as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS incidents (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    numer_maszyny TEXT NOT NULL,
                    opis TEXT NOT NULL,
                    czas_naprawy_estymowany TEXT NOT NULL
                )
            """)

    def save_incident_worker(self, machine, description, result_queue):
        """Metoda wykonywana w osobnym wątku"""
        try:
            time.sleep(3)
            repair_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

            with sqlite3.connect(self.db_name) as conn:
                conn.execute(
                    "INSERT INTO incidents (numer_maszyny, opis, czas_naprawy_estymowany) VALUES (?, ?, ?)",
                    (machine, description, repair_time)
                )
                conn.commit()

            result_queue.put(("SUCCESS", "Zgłoszenie zapisane poprawnie."))
        except Exception as e:
            result_queue.put(("ERROR", str(e)))


class App(tk.Tk):
    def __init__(self, model):
        super().__init__()
        self.model = model
        self.queue = queue.Queue()

        self.title("System Monitorowania Awarii Maszyn")
        self.geometry("400x300")

        self.machine_var = tk.StringVar(value="M1")

        self.build_ui()

    def build_ui(self):
        tk.Label(self, text="Numer maszyny:").pack(pady=5)

        machines = ["M1", "M2", "M3"]
        tk.OptionMenu(self, self.machine_var, *machines).pack()

        tk.Label(self, text="Opis usterki:").pack(pady=5)
        self.text_desc = tk.Text(self, height=5, width=40)
        self.text_desc.pack()

        self.btn_save = tk.Button(self, text="Zapisz zgłoszenie", command=self.handle_save)
        self.btn_save.pack(pady=10)

        self.status_label = tk.Label(self, text="Gotowy", fg="green")
        self.status_label.pack()

    def handle_save(self):
        description = self.text_desc.get("1.0", tk.END).strip()
        machine = self.machine_var.get()

        if not description:
            messagebox.showwarning("Błąd", "Opis usterki nie może być pusty!")
            return

        self.btn_save.config(state="disabled")
        self.status_label.config(
            text="TRWA PRZESYŁANIE DANYCH...",
            fg="red"
        )

        thread = threading.Thread(
            target=self.model.save_incident_worker,
            args=(machine, description, self.queue),
            daemon=True
        )
        thread.start()

        self.check_queue()

    def check_queue(self):
        try:
            status, message = self.queue.get_nowait()

            if status == "SUCCESS":
                messagebox.showinfo("Sukces", message)
                self.text_desc.delete("1.0", tk.END)
                self.status_label.config(text="Gotowy", fg="green")
            else:
                messagebox.showerror("Błąd", message)
                self.status_label.config(text="Błąd zapisu", fg="red")

            self.btn_save.config(state="normal")

        except queue.Empty:
            self.after(100, self.check_queue)


if __name__ == "__main__":
    model = MaintenanceModel()
    app = App(model)
    app.mainloop()
