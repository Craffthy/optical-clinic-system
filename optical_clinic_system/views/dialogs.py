import tkinter as tk
import sqlite3
from tkinter import ttk, messagebox
from datetime import date
from services.validation import required, integer, decimal, valid_date
from models.repository import Repository

class FormDialog(tk.Toplevel):
    def __init__(self, parent, title, fields, initial=None, on_save=None, size="520x620"):
        super().__init__(parent)
        self.title(title)
        self.geometry(size)
        self.resizable(False, True)
        self.transient(parent)
        self.grab_set()
        self.fields = fields
        self.initial = initial or {}
        self.on_save = on_save
        self.widgets = {}
        self._build()
        self.protocol("WM_DELETE_WINDOW", self.destroy)

    def _build(self):
        outer = ttk.Frame(self, padding=18)
        outer.pack(fill="both", expand=True)
        canvas = tk.Canvas(outer, highlightthickness=0)
        scrollbar = ttk.Scrollbar(outer, orient="vertical", command=canvas.yview)
        body = ttk.Frame(canvas)
        body.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
        canvas.create_window((0, 0), window=body, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)
        canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

        for row, field in enumerate(self.fields):
            key, label, kind, options = (field + (None,))[:4]
            ttk.Label(body, text=label).grid(row=row, column=0, sticky="w", padx=(0, 12), pady=7)
            value = self.initial.get(key, "")
            if kind == "combo":
                widget = ttk.Combobox(body, values=options, state="readonly", width=32)
                if value:
                    widget.set(value)
                elif options:
                    widget.set(options[0])
            elif kind == "text":
                widget = tk.Text(body, width=34, height=3)
                if value:
                    widget.insert("1.0", value)
            else:
                widget = ttk.Entry(body, width=36)
                if value != "":
                    widget.insert(0, str(value))
            widget.grid(row=row, column=1, sticky="ew", pady=7)
            self.widgets[key] = (widget, kind)
        body.columnconfigure(1, weight=1)
        ttk.Button(outer, text="Save", command=self._save).pack(fill="x", pady=(12, 0))

    def _save(self):
        data = {}
        try:
            for field in self.fields:
                key, label, kind = field[:3]
                widget, _ = self.widgets[key]
                raw = widget.get("1.0", "end").strip() if kind == "text" else widget.get().strip()
                if key in ("name", "phone", "optometrist", "frame_model", "lens_type"):
                    data[key] = required(raw, label)
                elif key == "age":
                    data[key] = integer(raw, label, 0, 120)
                elif key in ("re_axis", "le_axis"):
                    data[key] = integer(raw, label, 0, 180)
                elif key in ("re_sph", "re_cyl", "le_sph", "le_cyl", "total_cost", "advance_paid", "amount"):
                    data[key] = decimal(raw, label, 0 if key in ("total_cost", "advance_paid", "amount") else None)
                elif key in ("exam_date", "order_date", "payment_date"):
                    data[key] = valid_date(raw, label)
                elif key == "expected_delivery":
                    data[key] = valid_date(raw, label, optional=True)
                else:
                    data[key] = raw
            if self.on_save:
                self.on_save(data)
            self.destroy()
        except ValueError as exc:
            messagebox.showerror("Invalid input", str(exc), parent=self)
        except sqlite3.IntegrityError as exc:
            messagebox.showerror(
                "Database constraint",
                "This record is linked to other records or violates a database rule.\\n\\n"
                + str(exc), parent=self
            )
        except sqlite3.Error as exc:
            messagebox.showerror("Database error", f"SQLite could not complete the operation.\\n\\n{exc}", parent=self)
        except (KeyError, TypeError) as exc:
            messagebox.showerror("Form error", f"Please check the selected values.\\n\\n{exc}", parent=self)
        except Exception as exc:
            messagebox.showerror("Unexpected error", f"An unexpected problem occurred.\\n\\n{exc}", parent=self)

class PatientDialog(FormDialog):
    FIELDS = [
        ("name", "Patient name", "entry"),
        ("age", "Age", "entry"),
        ("phone", "Phone number", "entry"),
        ("gender", "Gender", "combo", ["", "Female", "Male", "Other"]),
        ("address", "Address", "text"),
    ]
    def __init__(self, parent, initial=None, on_save=None):
        super().__init__(parent, "Patient details", self.FIELDS, initial, on_save, "560x430")

class PrescriptionDialog(FormDialog):
    FIELDS = [
        ("patient_id", "Patient", "combo", []),
        ("exam_date", "Exam date (YYYY-MM-DD)", "entry"),
        ("re_sph", "Right eye SPH", "entry"),
        ("re_cyl", "Right eye CYL", "entry"),
        ("re_axis", "Right eye AXIS (0-180)", "entry"),
        ("le_sph", "Left eye SPH", "entry"),
        ("le_cyl", "Left eye CYL", "entry"),
        ("le_axis", "Left eye AXIS (0-180)", "entry"),
        ("optometrist", "Optometrist", "entry"),
        ("notes", "Notes", "text"),
    ]
    def __init__(self, parent, initial=None, on_save=None):
        patients = Repository.patients()
        self.patient_map = {f'{p["patient_id"]} - {p["name"]}': p["patient_id"] for p in patients}
        fields = list(self.FIELDS)
        fields[0] = ("patient_label", "Patient", "combo", list(self.patient_map))
        data = dict(initial or {})
        if data.get("patient_id"):
            for label, pid in self.patient_map.items():
                if pid == data["patient_id"]:
                    data["patient_label"] = label
                    break
        def save(values):
            values["patient_id"] = self.patient_map[values.pop("patient_label")]
            on_save(values)
        super().__init__(parent, "Prescription details", fields, data, save, "600x690")

class OrderDialog(FormDialog):
    FIELDS = [
        ("rx_id", "Prescription", "combo", []),
        ("frame_model", "Frame model", "entry"),
        ("lens_type", "Lens type", "combo", ["Anti-glare", "Blue-cut", "Bifocal", "Progressive"]),
        ("total_cost", "Total cost", "entry"),
        ("advance_paid", "Advance paid", "entry"),
        ("delivery_status", "Delivery status", "combo", ["Pending", "In Progress", "Ready", "Delivered", "Cancelled"]),
        ("order_date", "Order date (YYYY-MM-DD)", "entry"),
        ("expected_delivery", "Expected delivery (YYYY-MM-DD)", "entry"),
        ("notes", "Notes", "text"),
    ]
    def __init__(self, parent, initial=None, on_save=None):
        prescriptions = Repository.prescriptions()
        self.rx_map = {f'{r["rx_id"]} - {r["patient_name"]} ({r["exam_date"]})': r["rx_id"] for r in prescriptions}
        fields = list(self.FIELDS)
        fields[0] = ("rx_label", "Prescription", "combo", list(self.rx_map))
        data = dict(initial or {})
        if data.get("rx_id"):
            for label, rid in self.rx_map.items():
                if rid == data["rx_id"]:
                    data["rx_label"] = label
                    break
        def save(values):
            values["rx_id"] = self.rx_map[values.pop("rx_label")]
            values["balance_due"] = round(values["total_cost"] - values["advance_paid"], 2)
            if values["advance_paid"] > values["total_cost"]:
                raise ValueError("Advance paid cannot exceed total cost.")
            on_save(values)
        super().__init__(parent, "Spectacle order", fields, data, save, "600x650")

class PaymentDialog(FormDialog):
    FIELDS = [
        ("order_id", "Order", "combo", []),
        ("amount", "Payment amount", "entry"),
        ("payment_date", "Payment date (YYYY-MM-DD)", "entry"),
        ("payment_method", "Payment method", "combo", ["Cash", "UPI", "Card", "Bank transfer"]),
        ("notes", "Notes", "text"),
    ]
    def __init__(self, parent, on_save=None):
        orders = Repository.orders()
        self.order_map = {f'#{o["order_id"]} - {o["patient_name"]} (Due: {o["balance_due"]:.2f})': o["order_id"]
                          for o in orders if o["balance_due"] > 0}
        fields = list(self.FIELDS)
        fields[0] = ("order_label", "Order", "combo", list(self.order_map))
        def save(values):
            values["order_id"] = self.order_map[values.pop("order_label")]
            on_save(values)
        super().__init__(parent, "Record payment", fields, {"payment_date": str(date.today())}, save, "560x430")
