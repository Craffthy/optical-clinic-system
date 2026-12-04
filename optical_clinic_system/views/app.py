import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import csv
import sqlite3
from datetime import date
from database.db import initialize_database
from models.repository import Repository
from views.dialogs import PatientDialog, PrescriptionDialog, OrderDialog, PaymentDialog

class OpticalClinicApp(tk.Tk):
    def __init__(self):
        super().__init__()
        initialize_database()
        self.title("Optical Clinic | Prescription & Spectacle Orders")
        self.geometry("1250x760")
        self.minsize(1050, 650)
        self.configure(bg="#f3f5f8")
        self._style()
        self._layout()
        self.show_dashboard()

    def _style(self):
        style = ttk.Style(self)
        try:
            style.theme_use("clam")
        except tk.TclError:
            pass
        style.configure("Treeview", rowheight=29, font=("Arial", 10))
        style.configure("Treeview.Heading", font=("Arial", 10, "bold"))
        style.configure("TButton", padding=7)
        style.configure("Title.TLabel", font=("Arial", 19, "bold"))
        style.configure("Sub.TLabel", font=("Arial", 10), foreground="#5d6878")

    def _layout(self):
        header = tk.Frame(self, bg="#172b4d", height=66)
        header.pack(fill="x")
        tk.Label(header, text="OPTICAL CLINIC", bg="#172b4d", fg="white",
                 font=("Arial", 17, "bold")).pack(side="left", padx=22, pady=16)
        tk.Label(header, text="Prescription & Spectacle Order System", bg="#172b4d",
                 fg="#dce6f5", font=("Arial", 10)).pack(side="left", pady=20)
        shell = ttk.Frame(self)
        shell.pack(fill="both", expand=True)
        self.sidebar = tk.Frame(shell, bg="#203858", width=205)
        self.sidebar.pack(side="left", fill="y")
        self.sidebar.pack_propagate(False)
        self.content = ttk.Frame(shell, padding=22)
        self.content.pack(side="left", fill="both", expand=True)
        nav = [
            ("Dashboard", self.show_dashboard),
            ("Patients", self.show_patients),
            ("Prescriptions", self.show_prescriptions),
            ("Spectacle Orders", self.show_orders),
            ("Payments", self.show_payments),
            ("Reports / Export", self.show_reports),
        ]
        for label, command in nav:
            tk.Button(self.sidebar, text=label, command=command, anchor="w",
                      bg="#203858", fg="white", activebackground="#31547d",
                      activeforeground="white", relief="flat", bd=0,
                      font=("Arial", 11), padx=20, pady=13).pack(fill="x", padx=8, pady=3)
        tk.Label(self.sidebar, text="Local database • SQLite", bg="#203858",
                 fg="#b9c9dc", font=("Arial", 8)).pack(side="bottom", pady=18)

    def _clear(self):
        for child in self.content.winfo_children():
            child.destroy()

    def _heading(self, title, subtitle=""):
        ttk.Label(self.content, text=title, style="Title.TLabel").pack(anchor="w")
        if subtitle:
            ttk.Label(self.content, text=subtitle, style="Sub.TLabel").pack(anchor="w", pady=(4, 16))
        else:
            ttk.Frame(self.content, height=16).pack()

    def _tree(self, columns, headings, rows, widths=None):
        wrap = ttk.Frame(self.content)
        wrap.pack(fill="both", expand=True, pady=(12, 0))
        tree = ttk.Treeview(wrap, columns=columns, show="headings")
        y = ttk.Scrollbar(wrap, orient="vertical", command=tree.yview)
        x = ttk.Scrollbar(wrap, orient="horizontal", command=tree.xview)
        tree.configure(yscrollcommand=y.set, xscrollcommand=x.set)
        tree.grid(row=0, column=0, sticky="nsew")
        y.grid(row=0, column=1, sticky="ns")
        x.grid(row=1, column=0, sticky="ew")
        wrap.rowconfigure(0, weight=1)
        wrap.columnconfigure(0, weight=1)
        for i, col in enumerate(columns):
            tree.heading(col, text=headings[i])
            tree.column(col, width=(widths[i] if widths else 130), minwidth=75, anchor="w")
        for row in rows:
            tree.insert("", "end", values=[("" if v is None else v) for v in row])
        return tree

    def _toolbar(self, add_text, add_command, refresh_command, search_command=None):
        bar = ttk.Frame(self.content)
        bar.pack(fill="x", pady=5)
        ttk.Button(bar, text=add_text, command=add_command).pack(side="left")
        ttk.Button(bar, text="Refresh", command=refresh_command).pack(side="left", padx=8)
        if search_command:
            self.search_var = tk.StringVar()
            entry = ttk.Entry(bar, textvariable=self.search_var, width=28)
            entry.pack(side="right", padx=(8, 0))
            entry.bind("<Return>", lambda e: search_command(self.search_var.get()))
            ttk.Button(bar, text="Search", command=lambda: search_command(self.search_var.get())).pack(side="right")

    def show_dashboard(self):
        self._clear()
        self._heading("Dashboard", "Overview of clinic activity")
        stats = Repository.dashboard()
        cards = [
            ("Patients", stats["patients"]), ("Prescriptions", stats["prescriptions"]),
            ("Total orders", stats["orders"]), ("Pending deliveries", stats["pending"]),
            ("Payments received", f'₹ {stats["revenue"]:,.2f}'), ("Outstanding balance", f'₹ {stats["balance"]:,.2f}')
        ]
        grid = ttk.Frame(self.content)
        grid.pack(fill="x", pady=15)
        for i, (label, value) in enumerate(cards):
            card = tk.Frame(grid, bg="white", highlightbackground="#dce2ea", highlightthickness=1)
            card.grid(row=i//3, column=i%3, sticky="nsew", padx=7, pady=7, ipadx=18, ipady=22)
            tk.Label(card, text=label, bg="white", fg="#627086", font=("Arial", 10)).pack(anchor="w")
            tk.Label(card, text=str(value), bg="white", fg="#172b4d",
                     font=("Arial", 20, "bold")).pack(anchor="w", pady=(8, 0))
            grid.columnconfigure(i%3, weight=1)
        ttk.Label(self.content, text="Recent spectacle orders", font=("Arial", 13, "bold")).pack(anchor="w", pady=(25, 5))
        rows = Repository.orders()[:8]
        self._tree(("id","patient","frame","lens","total","due","status"),
                   ("Order #","Patient","Frame","Lens","Total (₹)","Due (₹)","Status"),
                   [(r["order_id"],r["patient_name"],r["frame_model"],r["lens_type"],
                     f'{r["total_cost"]:.2f}',f'{r["balance_due"]:.2f}',r["delivery_status"]) for r in rows],
                   [75,160,140,120,100,100,120])

    def show_patients(self, search=""):
        self._clear()
        self._heading("Patients", "Register and maintain patient information")
        self._toolbar("+ Add patient", self.add_patient, self.show_patients,
                      lambda q: self.show_patients(q))
        rows = Repository.patients(search)
        tree = self._tree(("id","name","age","phone","gender","address"),
                          ("Patient ID","Name","Age","Phone","Gender","Address"),
                          [(r["patient_id"],r["name"],r["age"],r["phone"],r["gender"],r["address"]) for r in rows],
                          [85,180,65,140,100,280])
        self._selection_actions(tree, "patient")

    def _selection_actions(self, tree, kind):
        bar = ttk.Frame(self.content)
        bar.pack(fill="x", pady=10)
        def selected():
            item = tree.selection()
            if not item:
                messagebox.showwarning("Select a record", "Please select a row first.", parent=self)
                return None
            return tree.item(item[0], "values")[0]
        ttk.Button(bar, text="Edit selected", command=lambda: self.edit_record(kind, selected())).pack(side="left")
        ttk.Button(bar, text="Delete selected", command=lambda: self.delete_record(kind, selected())).pack(side="left", padx=8)

    def add_patient(self):
        PatientDialog(self, on_save=lambda d: (Repository.save_patient(
            (d["name"],d["age"],d["phone"],d["gender"],d["address"])), self.show_patients()))

    def show_prescriptions(self, search=""):
        self._clear()
        self._heading("Prescriptions", "Eye examination details for each patient")
        self._toolbar("+ Add prescription", self.add_prescription, self.show_prescriptions,
                      lambda q: self.show_prescriptions(q))
        rows = Repository.prescriptions(search)
        tree = self._tree(("id","patient","date","re_sph","re_cyl","re_axis","le_sph","le_cyl","le_axis","optometrist"),
            ("RX ID","Patient","Exam date","R SPH","R CYL","R AXIS","L SPH","L CYL","L AXIS","Optometrist"),
            [(r["rx_id"],r["patient_name"],r["exam_date"],r["re_sph"],r["re_cyl"],r["re_axis"],
              r["le_sph"],r["le_cyl"],r["le_axis"],r["optometrist"]) for r in rows],
            [65,145,100,75,75,75,75,75,75,130])
        self._selection_actions(tree, "prescription")

    def add_prescription(self):
        if not Repository.patients():
            messagebox.showinfo("Add patient first", "Register a patient before creating a prescription.", parent=self)
            return
        PrescriptionDialog(self, on_save=lambda d: (Repository.save_prescription(tuple(d[k] for k in
            ("patient_id","exam_date","re_sph","re_cyl","re_axis","le_sph","le_cyl","le_axis","optometrist","notes"))),
            self.show_prescriptions()))

    def show_orders(self, search=""):
        self._clear()
        self._heading("Spectacle orders", "Create orders and track fulfilment")
        self._toolbar("+ New order", self.add_order, self.show_orders, lambda q: self.show_orders(q))
        rows = Repository.orders(search)
        tree = self._tree(("id","patient","rx","frame","lens","total","advance","due","status","date"),
            ("Order #","Patient","RX ID","Frame","Lens type","Total","Advance","Due","Status","Order date"),
            [(r["order_id"],r["patient_name"],r["rx_id"],r["frame_model"],r["lens_type"],
              f'{r["total_cost"]:.2f}',f'{r["advance_paid"]:.2f}',f'{r["balance_due"]:.2f}',
              r["delivery_status"],r["order_date"]) for r in rows],
            [65,130,65,120,110,85,85,85,110,100])
        self._selection_actions(tree, "order")

    def add_order(self):
        if not Repository.prescriptions():
            messagebox.showinfo("Prescription required", "Create a prescription before placing an order.", parent=self)
            return
        OrderDialog(self, on_save=lambda d: (Repository.save_order(tuple(d[k] for k in
            ("rx_id","frame_model","lens_type","total_cost","advance_paid","balance_due","delivery_status",
             "order_date","expected_delivery","notes"))), self.show_orders()))

    def show_payments(self):
        self._clear()
        self._heading("Payments", "Record and review customer payments")
        bar = ttk.Frame(self.content)
        bar.pack(fill="x")
        ttk.Button(bar, text="+ Record payment", command=self.add_payment).pack(side="left")
        ttk.Button(bar, text="Refresh", command=self.show_payments).pack(side="left", padx=8)
        rows = Repository.payments()
        self._tree(("id","order","patient","amount","date","method","notes"),
            ("Payment ID","Order #","Patient","Amount (₹)","Date","Method","Notes"),
            [(r["payment_id"],r["order_id"],r["patient_name"],f'{r["amount"]:.2f}',
              r["payment_date"],r["payment_method"],r["notes"]) for r in rows],
            [80,75,160,110,110,110,200])

    def add_payment(self):
        if not any(o["balance_due"] > 0 for o in Repository.orders()):
            messagebox.showinfo("No outstanding balance", "There are no orders with a remaining balance.", parent=self)
            return
        def save(d):
            Repository.add_payment(d["order_id"], d["amount"], d["payment_date"], d["payment_method"], d["notes"])
            self.show_payments()
        PaymentDialog(self, on_save=save)

    def show_reports(self):
        self._clear()
        self._heading("Reports & export", "Export clinic data as CSV files for spreadsheet analysis")
        for label, callback in [
            ("Export patients", lambda: self.export_csv("patients")),
            ("Export prescriptions", lambda: self.export_csv("prescriptions")),
            ("Export orders", lambda: self.export_csv("orders")),
            ("Export payments", lambda: self.export_csv("payments")),
        ]:
            ttk.Button(self.content, text=label, command=callback, width=28).pack(anchor="w", pady=8)

    def export_csv(self, kind):
        data_map = {
            "patients": (Repository.patients(), ["patient_id","name","age","phone","gender","address"]),
            "prescriptions": (Repository.prescriptions(), ["rx_id","patient_id","patient_name","exam_date","re_sph","re_cyl","re_axis","le_sph","le_cyl","le_axis","optometrist","notes"]),
            "orders": (Repository.orders(), ["order_id","rx_id","patient_id","patient_name","frame_model","lens_type","total_cost","advance_paid","balance_due","delivery_status","order_date","expected_delivery","notes"]),
            "payments": (Repository.payments(), ["payment_id","order_id","patient_name","amount","payment_date","payment_method","notes"]),
        }
        rows, columns = data_map[kind]
        path = filedialog.asksaveasfilename(defaultextension=".csv", filetypes=[("CSV files","*.csv")],
                                            initialfile=f"{kind}.csv")
        if not path:
            return
        with open(path, "w", newline="", encoding="utf-8-sig") as file:
            writer = csv.writer(file)
            writer.writerow(columns)
            for row in rows:
                writer.writerow([row[c] if c in row.keys() else "" for c in columns])
        messagebox.showinfo("Export complete", f"Saved {len(rows)} records to:\n{path}", parent=self)

    def edit_record(self, kind, record_id):
        if not record_id:
            return
        if kind == "patient":
            r = Repository.patient(record_id)
            initial = dict(r)
            def save(d):
                Repository.save_patient((d["name"],d["age"],d["phone"],d["gender"],d["address"]), record_id)
                self.show_patients()
            PatientDialog(self, initial, save)
        elif kind == "prescription":
            r = Repository.prescription(record_id)
            if not r: return
            initial = dict(r)
            def save(d):
                Repository.save_prescription(tuple(d[k] for k in
                    ("patient_id","exam_date","re_sph","re_cyl","re_axis","le_sph","le_cyl","le_axis","optometrist","notes")), record_id)
                self.show_prescriptions()
            PrescriptionDialog(self, initial, save)
        elif kind == "order":
            r = Repository.order(record_id)
            if not r: return
            initial = dict(r)
            def save(d):
                Repository.save_order(tuple(d[k] for k in
                    ("rx_id","frame_model","lens_type","total_cost","advance_paid","balance_due","delivery_status",
                     "order_date","expected_delivery","notes")), record_id)
                self.show_orders()
            OrderDialog(self, initial, save)

    def delete_record(self, kind, record_id):
        if not record_id:
            return
        if not messagebox.askyesno("Confirm delete", "Delete the selected record? This cannot be undone.", parent=self):
            return
        try:
            {"patient": Repository.delete_patient,
             "prescription": Repository.delete_prescription,
             "order": Repository.delete_order}[kind](record_id)
            {"patient": self.show_patients,
             "prescription": self.show_prescriptions,
             "order": self.show_orders}[kind]()
        except Exception as exc:
            messagebox.showerror("Cannot delete", f"This record may be linked to other records.\n\n{exc}", parent=self)
