# Electric Bill Management System (EBMS)

A modern, desktop-based billing system that helps small utilities manage customers,
generate bills using slab rates, track payments, and export invoices and receipts.
Built with Python, Tkinter, and SQLite.

## Highlights

- Secure admin login with hashed passwords
- Customer registration and management
- Slab-based bill calculation
- Bill listing with customer filters
- Pay bills and generate PDF invoices/receipts
- SQLite storage for reliability and persistence

## Tech Stack

- Python 3.x
- Tkinter (GUI)
- SQLite (database)
- ReportLab (PDF export)
- Pillow (images)
- bcrypt (password hashing)

## Getting Started

1. Clone the repository:
```bash
git clone https://github.com/Amrut735/Electric-Bill-Management-System.git
cd Electric-Bill-Management-System
```

2. Install dependencies:
```bash
pip install -r requirements.txt
```

3. Run the app:
```bash
python electric_bill_system.py
```

## Default Login

- Username: `admin`
- Password: `password`

You can reset the admin password from the login screen.

## Project Structure

- `electric_bill_system.py` - Main Tkinter application
- `db.py` - SQLite data access layer
- `ebms.db` - Auto-created database
- `invoices/` - Generated invoice PDFs
- `receipts/` - Generated receipt PDFs
- `requirements.txt` - Python dependencies

## Features Detail

- **Customer Management**: add and view customers
- **Billing**: generate bills with slab rates
- **Payments**: mark bills as paid
- **PDF Export**: invoices and receipts for every payment
- **Search/Filter**: view bills by customer ID

## Screens

You can add screenshots in a `screenshots/` folder and link them here:

```
![Dashboard](screenshots/dashboard.png)
![Generate Bill](screenshots/generate-bill.png)
```

## Future Improvements

- Role-based access (admin/staff)
- Monthly reports and analytics
- Customer portal view
- Email bill/receipt delivery

## License

MIT License. See `LICENSE`.
