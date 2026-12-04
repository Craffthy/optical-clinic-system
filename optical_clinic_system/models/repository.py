from database.db import get_connection

class Repository:
    """Small data-access layer. UI code should not write SQL directly."""

    @staticmethod
    def _rows(query, params=()):
        with get_connection() as conn:
            return conn.execute(query, params).fetchall()

    @staticmethod
    def _one(query, params=()):
        with get_connection() as conn:
            return conn.execute(query, params).fetchone()

    @staticmethod
    def _execute(query, params=()):
        with get_connection() as conn:
            cur = conn.execute(query, params)
            return cur.lastrowid

    # Patients
    @classmethod
    def patients(cls, search=""):
        term = f"%{search.strip()}%"
        return cls._rows(
            """SELECT * FROM patients
               WHERE name LIKE ? OR phone LIKE ? OR CAST(patient_id AS TEXT) LIKE ?
               ORDER BY patient_id DESC""", (term, term, term))

    @classmethod
    def patient(cls, patient_id):
        return cls._one("SELECT * FROM patients WHERE patient_id=?", (patient_id,))

    @classmethod
    def save_patient(cls, data, patient_id=None):
        if patient_id:
            cls._execute("""UPDATE patients SET name=?, age=?, phone=?, gender=?, address=?
                            WHERE patient_id=?""",
                         (*data, patient_id))
            return patient_id
        return cls._execute(
            "INSERT INTO patients(name,age,phone,gender,address) VALUES(?,?,?,?,?)", data)

    @classmethod
    def delete_patient(cls, patient_id):
        with get_connection() as conn:
            conn.execute("DELETE FROM patients WHERE patient_id=?", (patient_id,))

    # Prescriptions
    @classmethod
    def prescriptions(cls, search=""):
        term = f"%{search.strip()}%"
        return cls._rows("""SELECT r.*, p.name AS patient_name
            FROM prescriptions r JOIN patients p ON p.patient_id=r.patient_id
            WHERE p.name LIKE ? OR CAST(r.rx_id AS TEXT) LIKE ?
            ORDER BY r.rx_id DESC""", (term, term))

    @classmethod
    def prescription(cls, rx_id):
        return cls._one("SELECT * FROM prescriptions WHERE rx_id=?", (rx_id,))

    @classmethod
    def save_prescription(cls, data, rx_id=None):
        if rx_id:
            cls._execute("""UPDATE prescriptions SET patient_id=?, exam_date=?, re_sph=?, re_cyl=?,
                re_axis=?, le_sph=?, le_cyl=?, le_axis=?, optometrist=?, notes=? WHERE rx_id=?""",
                (*data, rx_id))
            return rx_id
        return cls._execute("""INSERT INTO prescriptions
            (patient_id,exam_date,re_sph,re_cyl,re_axis,le_sph,le_cyl,le_axis,optometrist,notes)
            VALUES(?,?,?,?,?,?,?,?,?,?)""", data)

    @classmethod
    def delete_prescription(cls, rx_id):
        with get_connection() as conn:
            conn.execute("DELETE FROM prescriptions WHERE rx_id=?", (rx_id,))

    # Orders
    @classmethod
    def orders(cls, search=""):
        term = f"%{search.strip()}%"
        return cls._rows("""SELECT o.*, r.patient_id, p.name AS patient_name, r.rx_id
            FROM orders o JOIN prescriptions r ON o.rx_id=r.rx_id
            JOIN patients p ON p.patient_id=r.patient_id
            WHERE p.name LIKE ? OR CAST(o.order_id AS TEXT) LIKE ? OR o.delivery_status LIKE ?
            ORDER BY o.order_id DESC""", (term, term, term))

    @classmethod
    def order(cls, order_id):
        return cls._one("SELECT * FROM orders WHERE order_id=?", (order_id,))

    @classmethod
    def save_order(cls, data, order_id=None):
        (rx_id, frame_model, lens_type, total_cost, advance_paid, balance_due,
         delivery_status, order_date, expected_delivery, notes) = data
        total_cost = round(float(total_cost), 2)
        advance_paid = round(float(advance_paid), 2)
        if total_cost < 0 or advance_paid < 0:
            raise ValueError("Order amounts cannot be negative.")
        if advance_paid > total_cost:
            raise ValueError("Advance paid cannot exceed total cost.")

        with get_connection() as conn:
            if order_id:
                order = conn.execute(
                    "SELECT * FROM orders WHERE order_id=?", (order_id,)
                ).fetchone()
                if not order:
                    raise ValueError("Order not found.")
                paid = conn.execute(
                    "SELECT COALESCE(SUM(amount), 0) FROM payments WHERE order_id=?",
                    (order_id,)
                ).fetchone()[0]
                # Payment history is append-only: edits must not rewrite recorded receipts.
                if abs(advance_paid - paid) > 0.009:
                    raise ValueError(
                        f"Recorded payments total ₹{paid:.2f}. "
                        "Do not edit Advance paid directly; record a payment instead."
                    )
                if total_cost < paid:
                    raise ValueError("Total cost cannot be less than payments already received.")
                balance_due = round(total_cost - paid, 2)
                conn.execute("""UPDATE orders SET rx_id=?, frame_model=?, lens_type=?, total_cost=?,
                    advance_paid=?, balance_due=?, delivery_status=?, order_date=?, expected_delivery=?,
                    notes=? WHERE order_id=?""",
                    (rx_id, frame_model, lens_type, total_cost, paid, balance_due,
                     delivery_status, order_date, expected_delivery, notes, order_id))
                return order_id

            balance_due = round(total_cost - advance_paid, 2)
            cur = conn.execute("""INSERT INTO orders
                (rx_id,frame_model,lens_type,total_cost,advance_paid,balance_due,delivery_status,
                 order_date,expected_delivery,notes) VALUES(?,?,?,?,?,?,?,?,?,?)""",
                (rx_id, frame_model, lens_type, total_cost, advance_paid, balance_due,
                 delivery_status, order_date, expected_delivery, notes))
            new_order_id = cur.lastrowid
            if advance_paid > 0:
                conn.execute("""INSERT INTO payments
                    (order_id, amount, payment_date, payment_method, notes)
                    VALUES(?,?,?,?,?)""",
                    (new_order_id, advance_paid, order_date, "Cash", "Initial advance payment"))
            return new_order_id

    @classmethod
    def delete_order(cls, order_id):
        with get_connection() as conn:
            conn.execute("DELETE FROM orders WHERE order_id=?", (order_id,))

    @classmethod
    def add_payment(cls, order_id, amount, payment_date, method, notes=""):
        with get_connection() as conn:
            order = conn.execute("SELECT * FROM orders WHERE order_id=?", (order_id,)).fetchone()
            if not order:
                raise ValueError("Order not found.")
            if amount <= 0:
                raise ValueError("Payment must be greater than zero.")
            if amount > order["balance_due"]:
                raise ValueError("Payment cannot exceed the remaining balance.")
            conn.execute("""INSERT INTO payments(order_id,amount,payment_date,payment_method,notes)
                            VALUES(?,?,?,?,?)""", (order_id, amount, payment_date, method, notes))
            new_advance = order["advance_paid"] + amount
            new_balance = order["total_cost"] - new_advance
            conn.execute("""UPDATE orders SET advance_paid=?, balance_due=? WHERE order_id=?""",
                         (new_advance, new_balance, order_id))

    @classmethod
    def payments(cls, order_id=None):
        if order_id:
            return cls._rows("""SELECT * FROM payments WHERE order_id=? ORDER BY payment_id DESC""",
                             (order_id,))
        return cls._rows("""SELECT pay.*, p.name AS patient_name FROM payments pay
            JOIN orders o ON o.order_id=pay.order_id
            JOIN prescriptions r ON r.rx_id=o.rx_id
            JOIN patients p ON p.patient_id=r.patient_id
            ORDER BY pay.payment_id DESC""")

    @classmethod
    def dashboard(cls):
        return {
            "patients": cls._one("SELECT COUNT(*) n FROM patients")["n"],
            "prescriptions": cls._one("SELECT COUNT(*) n FROM prescriptions")["n"],
            "orders": cls._one("SELECT COUNT(*) n FROM orders")["n"],
            "pending": cls._one("SELECT COUNT(*) n FROM orders WHERE delivery_status != 'Delivered'")["n"],
            "revenue": cls._one("SELECT COALESCE(SUM(amount),0) n FROM payments")["n"],
            "balance": cls._one("SELECT COALESCE(SUM(balance_due),0) n FROM orders")["n"],
        }
