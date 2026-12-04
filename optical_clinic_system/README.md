# Optical Clinic Prescription & Spectacle Order System

A beginner-friendly desktop mini-project built with **Python, Tkinter/ttk and SQLite**.

## Requirements
- Python 3.9 or newer
- Tkinter (included with most standard Python installations)
- No third-party packages are required

## Run
1. Extract the ZIP file.
2. Open a terminal/PowerShell in the `optical_clinic_system` folder (the folder containing `main.py`).
3. Run:

   ```bash
   python main.py
   ```

   On some systems use `python3 main.py`.

If using Anaconda, you can run `conda run -n base python main.py` from this folder.

## Features
- Dashboard with patient, prescription, order, payment and outstanding-balance summaries
- Patient create, read, search, update and delete
- Prescription create, read, search, update and delete
- Spectacle order create, read, search, update and delete
- Record payments and view an append-only payment history
- CSV exports for patients, prescriptions, orders and payments
- SQLite foreign keys, parameterized SQL queries and input validation

## Database tables
- `patients`: patient details
- `prescriptions`: right/left eye prescription values; each belongs to a patient
- `orders`: frame/lens order details; each belongs to a prescription
- `payments`: individual receipts; each belongs to an order

Relationships: `patients 1 -> many prescriptions`, `prescriptions 1 -> many orders`,
and `orders 1 -> many payments`.

## Payment accounting
When a new order is saved with an advance amount, the application now also creates
an initial payment receipt (Cash, dated on the order date). Later payments are
stored as separate receipts. The order's `advance_paid` is the sum of its receipts
and `balance_due` is `total_cost - advance_paid`.

Payment history is intentionally append-only in this student version: receipts
cannot be edited or deleted through the UI. When editing an order, do not change
the Advance paid field; use **Payments -> Record payment** to record money received.
The app includes a startup migration that adds a receipt for any old order advance
that was not previously represented in the payments table. The migration is designed
to avoid adding the same amount twice.

## Important notes
- The SQLite database is created automatically at `database/optical_clinic.db`.
- Back up this database file before moving or changing the project.
- Use fictional/sample patient information for demonstrations; do not put real patient
  information into screenshots or a class video.
- This is an educational mini-project, not a production clinic system. It does not
  include login/role management, encrypted backups, audit controls or printer integration.

## Suggested demonstration
1. Launch the application and show the dashboard.
2. Add a sample patient and show it in the Patients table.
3. Add a prescription for that patient.
4. Create an order with a non-zero advance and show that it appears in Payments.
5. Record another payment and show the updated balance and dashboard totals.
6. Edit/search records and demonstrate that deleting a linked record is safely blocked.
7. Open `database/optical_clinic.db` with DB Browser for SQLite to show the four tables.

## Project structure
- `main.py`: application entry point
- `database/db.py`: database schema, connection handling and migration
- `models/repository.py`: parameterized SQL and data operations
- `services/validation.py`: reusable input validation
- `views/dialogs.py`: Tkinter data-entry forms and exception messages
- `views/app.py`: main window, navigation, tables and CSV exports
