# Medicine Shop Management System

A Python desktop application for managing a medicine shop's inventory, sales, and supplier records. Built as an academic project, it demonstrates a Tkinter interface connected to a MySQL database, with separate modules for database operations and application screens.

## Features

- **Admin accounts:** Create accounts, log in, and log out. Account passwords are hashed with bcrypt.
- **Dashboard:** View medicine counts, low-stock and expiry indicators, and the five most recently added medicines.
- **Medicine management:** Add, view, update, delete, and search medicines by name, generic, or strength. Records include price, stock, expiry date, and numeric rack number.
- **Rack numbers:** Assign positive whole-number racks, including the same rack for multiple medicines. Legacy records without a rack display **Not assigned** in medicine lists, billing, and inventory reports.
- **Sales and billing:** Search medicines, check stock and rack numbers, add quantities to a cart, remove items, and calculate totals. Expired medicines, invalid quantities, and insufficient stock are rejected.
- **Transactional checkout:** Save sales and sale items and reduce stock together. Adding items to the cart does not change database stock. Checkout rechecks availability and prices before saving.
- **Supplier management:** Add, update, delete, and search supplier contact records.
- **Reports:** View sales with optional date filters, individual sale details, current inventory with rack numbers, and low-stock or expiry alerts.
- **Desktop interface:** Dark theme with teal accents, reusable navigation screens, and a resizable application window.

Medicines referenced by sales history cannot be deleted. Historical sale items retain the unit price recorded at checkout.

## Technologies

| Technology | Role |
| --- | --- |
| Python | Application logic |
| Tkinter / ttk | Desktop interface |
| MySQL | Persistent data storage |
| mysql-connector-python | Database connection and parameterized queries |
| bcrypt | Admin password hashing and verification |
| decimal.Decimal | Sales amounts and billing calculations |
| unittest | Regression tests |

## Installation

### Prerequisites

- Python 3 with Tkinter and its Tcl/Tk runtime installed.
- MySQL **8.0.16 or later**, matching the collation and enforced CHECK constraints used in `schema.sql`.
- A MySQL account with permission to create the initial database and tables. Startup migrations also need permission to alter the `medicines` table.

Download or clone this repository, then open a terminal in its root directory.

### Set up a virtual environment

On Windows PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

On macOS or Linux:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

Install the dependencies:

```bash
python -m pip install -r requirements.txt
python -m pip install bcrypt
```

The separate bcrypt command is necessary because `auth.py` imports it, but it is not currently listed in `requirements.txt`. The requirements file also contains packages beyond those used by the desktop application.

Check that Tkinter opens correctly:

```bash
python -m tkinter
```

If this fails or reports a missing `init.tcl`, install or repair Tcl/Tk support for the Python interpreter used by the project. Tkinter is not installed through the project's pip requirements.

## MySQL database setup

### Fresh installation

1. Start your MySQL server.
2. Open MySQL Workbench, connect with your local database account, and open [`schema.sql`](schema.sql).
3. Execute the script. It creates the `pharmacy` database and its tables: `admins`, `medicines`, `suppliers`, `sales`, and `sale_items`.
4. Open `db.py` locally and set the connection's `host`, `user`, and `password` to your own MySQL settings. Keep `database` set to `pharmacy`.

The schema contains no sample medicines or admin accounts. The application provides account registration on first launch.

Connection settings are currently read directly from `db.py`; there is no implemented `.env` loader. Keep actual database passwords out of README examples, screenshots, and public commits.

### Existing database

When `db.py` is imported at application startup, its initialization functions:

- Create the admin, supplier, sales, and sale-item tables if they are missing.
- Inspect the `medicines` columns and add missing `generic`, `strength`, and `rack_number` fields.
- Leave existing records and existing columns in place.

The numeric rack column is `rack_number INT NULL` and is not unique. Existing medicines remain readable and sellable without a rack; assign a positive rack number when saving edits through the medicine form.

No manual SQL is needed for these supported field migrations. The `pharmacy` database and base `medicines` table must already exist before startup. For a fresh installation, execute `schema.sql` first; `CREATE TABLE IF NOT EXISTS` statements in that file do not migrate existing table definitions.

## Running the application

From the repository root, with the virtual environment active:

```bash
python app.py
```

`app.py` is the application entry point. On first launch, create an admin account and then log in. On later launches, use an existing account; the login screen also offers **Create new admin**.

## Usage

1. **Dashboard:** Review inventory counts and recent additions.
2. **Medicines:** Enter a name, strength, positive price, non-negative stock quantity, expiry date in `YYYY-MM-DD` format, and a positive rack number. Generic is optional. Select a row to edit or delete it, or use **Clear** to reset the form.
3. **Sales:** Search by medicine name, generic, or strength. Review its stock, price, expiry, and rack number, enter a positive quantity, and choose **Add to Cart**. Review the total and choose **Complete Sale** to save the transaction and reduce stock.
4. **Suppliers:** Maintain supplier names, contact people, phone numbers, email addresses, and addresses.
5. **Reports:** Use **Sales**, **Inventory**, or **Low Stock / Expiry**. Sales date filters accept `YYYY-MM-DD`; either boundary may be left empty. Select a sale and open its details to inspect items and totals.
6. **Logout:** Return to the login screen. The current cart and medicine and supplier forms are cleared.

Amounts are displayed in Bangladeshi taka (৳). Sales timestamps use a UTC+06:00 shop timezone.

## Project structure

```text
medicine-shop-management-system/
├── app.py                 # Main window, navigation, and entry point
├── login.py               # Login and account-registration screens
├── auth.py                # Admin queries and bcrypt password handling
├── dashboard.py           # Inventory summary and recent medicines
├── main.py                # Medicine management screen and shared UI helpers
├── medicine.py            # Medicine CRUD queries and rack validation
├── sales.py               # Medicine selection, cart, and billing screen
├── sale.py                # Cart validation and transactional checkout
├── suppliers.py           # Supplier management screen
├── supplier.py            # Supplier queries and search
├── reports.py             # Report screens and sale-details dialog
├── report.py              # Report queries and date validation
├── db.py                  # MySQL connection and startup migrations
├── schema.sql             # Fresh-installation database schema
├── requirements.txt       # Pinned Python dependencies
├── tests/
│   ├── test_rack_number.py
│   ├── test_sales.py
│   └── test_reports.py
└── README.md
```

## Tests

With the local database configured, run each suite in a separate Python process:

```bash
python -m unittest discover -s tests -p test_rack_number.py -v
python -m unittest discover -s tests -p test_sales.py -v
python -m unittest discover -s tests -p test_reports.py -v
```

The suites require MySQL and use connection-local temporary tables for fixtures. Importing the database module still runs the normal startup migrations. The report suite creates real Tkinter windows and needs a working graphical session and Tcl/Tk runtime. Run the suites separately because the sales suite closes the shared database connection during cleanup.

## Screenshots

Screenshots have not yet been added to this repository. For the project report or presentation, capture the following screens using demonstration data:

| Screen | Suggested content |
| --- | --- |
| Login | Admin login form without entered credentials |
| Dashboard | Inventory summary and recent medicines |
| Medicines | Medicine form, selected-ID badge, and Rack No. column |
| Sales / Billing | Medicine selection with rack number and a populated cart |
| Suppliers | Supplier form and list |
| Reports | Inventory with rack numbers and a sales-details window |

Save the images in a directory such as `docs/screenshots/` and add relative Markdown image links here when the files are available. Omit credentials and personal contact information from captures.
