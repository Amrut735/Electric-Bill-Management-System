import tkinter as tk
from tkinter import messagebox, simpledialog
from PIL import Image, ImageTk
import datetime
import os
from reportlab.pdfgen import canvas
import logging
import re
from typing import Dict

from db import (
    init_db,
    migrate_from_legacy_text_files,
    add_customer,
    customer_exists,
    list_customers,
    authenticate_user,
    update_user_password,
    add_bill,
    list_bills,
    get_bill,
    get_customer,
    mark_bill_paid,
    add_receipt,
)

# Configure logging
logging.basicConfig(
    filename="electric_bill_system.log",
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",
)

# Legacy text file names (used only for one-time migration)
CUSTOMER_FILE = "customers.txt"
BILL_FILE = "bills.txt"
RECEIPT_FILE = "receipts.txt"

# Theme
THEME = {
    "bg": "#F4F7FB",
    "card": "#FFFFFF",
    "primary": "#3A6EA5",
    "secondary": "#6C8EBF",
    "accent": "#7AA6C2",
    "text": "#1F2A44",
    "muted": "#5E6B84",
    "success": "#5C8D89",
    "warning": "#B58B63",
    "danger": "#B06C6C",
}

# Validation patterns
EMAIL_PATTERN = r"^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$"
PHONE_PATTERN = r"^\+?1?\d{9,15}$"

# Billing slabs (units, rate per unit)
BILLING_SLABS = [
    (100, 3.0),  # Up to 100 units
    (200, 5.0),  # Next 200 units (101-300)
    (float("inf"), 8.0),  # Above 300 units
]


class ValidationError(Exception):
    """Custom exception for validation errors."""

    pass


def validate_email(email: str) -> bool:
    """Validate email format."""
    return bool(re.match(EMAIL_PATTERN, email))


def validate_phone(phone: str) -> bool:
    """Validate phone number format."""
    return bool(re.match(PHONE_PATTERN, phone))


def ensure_storage_ready():
    """Ensure database exists and migrate legacy data once."""
    try:
        init_db()
        migrate_from_legacy_text_files(CUSTOMER_FILE, BILL_FILE, RECEIPT_FILE)
    except Exception as e:
        logging.error(f"Error preparing storage: {str(e)}")
        raise


class ElectricBillManagement:
    def __init__(self, root):
        self.root = root
        self.root.title("Electric Bill Management System")
        self.root.geometry("800x600")

        # Set up error handling
        self.root.report_callback_exception = self.handle_exception

        # Load background image
        try:
            self.bg_img = Image.open("background.png")
            self.bg_img = ImageTk.PhotoImage(self.bg_img.resize((800, 600)))
            logging.info("Background image loaded successfully")
        except Exception as e:
            self.bg_img = None
            logging.warning(f"Could not load background image: {str(e)}")

        ensure_storage_ready()
        self.main_screen()

    def set_background(self):
        """Set background image for the current screen."""
        if self.bg_img:
            bg_label = tk.Label(self.root, image=self.bg_img)
            bg_label.place(relwidth=1, relheight=1)
        else:
            bg_label = tk.Label(self.root, bg=THEME["bg"])
            bg_label.place(relwidth=1, relheight=1)

    def clear_screen(self):
        """Clear the screen."""
        for widget in self.root.winfo_children():
            widget.destroy()

    def create_title(self, parent, text):
        return tk.Label(
            parent,
            text=text,
            font=("Segoe UI", 22, "bold"),
            bg=THEME["card"],
            fg=THEME["text"],
        )

    def create_subtitle(self, parent, text):
        return tk.Label(
            parent,
            text=text,
            font=("Segoe UI", 11),
            bg=THEME["card"],
            fg=THEME["muted"],
        )

    def create_button(self, parent, text, command, style="primary", width=24):
        colors = {
            "primary": THEME["primary"],
            "secondary": THEME["secondary"],
            "accent": THEME["accent"],
            "success": THEME["success"],
            "warning": THEME["warning"],
            "danger": THEME["danger"],
        }
        return tk.Button(
            parent,
            text=text,
            font=("Segoe UI", 11, "bold"),
            bg=colors.get(style, THEME["primary"]),
            fg="white",
            activebackground=THEME["secondary"],
            activeforeground="white",
            width=width,
            relief=tk.FLAT,
            bd=0,
            command=command,
            cursor="hand2",
        )

    def create_card(self, width=520, height=430):
        card = tk.Frame(self.root, bg=THEME["card"], bd=0, highlightthickness=0)
        card.place(relx=0.5, rely=0.5, anchor=tk.CENTER, width=width, height=height)
        return card

    def main_screen(self):
        """Display the main screen with animations."""
        self.clear_screen()
        self.set_background()

        card = self.create_card()
        self.create_title(card, "Admin Login").pack(pady=(30, 6))
        self.create_subtitle(card, "Welcome back. Please sign in.").pack(pady=(0, 18))

        # Create and hide the widgets initially
        self.username_label = tk.Label(
            card, text="Username", font=("Segoe UI", 10), bg=THEME["card"], fg=THEME["muted"]
        )
        self.username_entry = tk.Entry(card, font=("Segoe UI", 11), bd=1, relief=tk.SOLID)
        self.password_label = tk.Label(
            card, text="Password", font=("Segoe UI", 10), bg=THEME["card"], fg=THEME["muted"]
        )
        self.password_entry = tk.Entry(card, show="*", font=("Segoe UI", 11), bd=1, relief=tk.SOLID)
        self.login_button = tk.Button(
            card,
            text="Login",
            font=("Segoe UI", 11, "bold"),
            bg=THEME["primary"],
            fg="white",
            activebackground=THEME["secondary"],
            activeforeground="white",
            width=20,
            relief=tk.FLAT,
            bd=0,
            command=self.login,
            cursor="hand2",
        )
        self.reset_password_button = tk.Button(
            card,
            text="Reset Admin Password",
            font=("Segoe UI", 9, "bold"),
            bg=THEME["warning"],
            fg="white",
            activebackground=THEME["accent"],
            activeforeground="white",
            width=20,
            relief=tk.FLAT,
            bd=0,
            command=self.reset_admin_password,
            cursor="hand2",
        )

        # Pack widgets with a delay for animation
        self.root.after(500, self.show_username)
        self.root.after(1000, self.show_password)
        self.root.after(1500, self.show_login_button)
        self.root.after(2000, self.show_reset_password_button)

        # Bind Enter key
        self.root.bind("<Return>", lambda event: self.login())

    def show_username(self):
        """Show the username label and entry."""
        self.username_label.pack(pady=(0, 4))
        self.username_entry.pack(ipadx=6, ipady=4, pady=(0, 12))

    def show_password(self):
        """Show the password label and entry."""
        self.password_label.pack(pady=(0, 4))
        self.password_entry.pack(ipadx=6, ipady=4, pady=(0, 16))

    def show_login_button(self):
        """Show the login button."""
        self.login_button.pack(pady=(0, 10))

    def show_reset_password_button(self):
        """Show the reset password button."""
        self.reset_password_button.pack(pady=(0, 10))

    def handle_exception(self, exc_type, exc_value, exc_traceback):
        """Handle uncaught exceptions."""
        logging.error(f"Uncaught exception: {exc_type.__name__}: {str(exc_value)}")
        messagebox.showerror("Error", f"An unexpected error occurred: {str(exc_value)}")

    def validate_customer_data(self, data: Dict[str, str]) -> None:
        """Validate customer data before saving."""
        if not all(data.values()):
            raise ValidationError("All fields are required")

        if not validate_email(data["email"]):
            raise ValidationError("Invalid email format")

        if not validate_phone(data["phone"]):
            raise ValidationError("Invalid phone number format")

        if not data["customer_id"].isalnum():
            raise ValidationError("Customer ID must be alphanumeric")

    def login(self):
        """Handle login functionality with logging."""
        username = self.username_entry.get()
        password = self.password_entry.get()

        try:
            if authenticate_user(username, password):
                logging.info("Admin login successful")
                self.show_dashboard()
            else:
                logging.warning(f"Failed login attempt for username: {username}")
                messagebox.showerror("Error", "Invalid username or password!")
        except Exception as e:
            logging.error(f"Login error: {str(e)}")
            messagebox.showerror("Error", "An error occurred during login")

    def reset_admin_password(self):
        """Reset the admin password with confirmation."""
        try:
            confirm = messagebox.askyesno(
                "Confirm Reset",
                "Reset admin password to a new value?",
            )
            if not confirm:
                return

            new_password = simpledialog.askstring(
                "New Password",
                "Enter new admin password:",
                show="*",
            )
            if not new_password:
                raise ValidationError("Password cannot be empty")

            updated = update_user_password("admin", new_password)
            if not updated:
                raise ValidationError("Admin user not found")

            messagebox.showinfo("Success", "Admin password updated.")
        except ValidationError as e:
            messagebox.showerror("Validation Error", str(e))
        except Exception as e:
            logging.error(f"Reset password error: {str(e)}")
            messagebox.showerror("Error", "Failed to reset password")

    def show_dashboard(self):
        """Display the admin dashboard."""
        self.clear_screen()
        self.set_background()

        card = self.create_card()
        self.create_title(card, "Admin Dashboard").pack(pady=(28, 6))
        self.create_subtitle(card, "Manage customers and billing").pack(pady=(0, 18))

        actions = [
            ("Add New Customer", self.show_new_customer_form, "success"),
            ("View All Customers", self.view_customers, "secondary"),
            ("Generate Bill", self.show_generate_bill_form, "accent"),
            ("View Bills", self.view_bills, "primary"),
            ("Pay Bill / Receipt", self.show_pay_bill_form, "warning"),
            ("Logout", self.main_screen, "danger"),
        ]
        for label, action, style in actions:
            self.create_button(card, label, action, style=style, width=26).pack(pady=6)

    def show_new_customer_form(self):
        """Display the new customer registration form."""
        self.clear_screen()
        self.set_background()

        card = self.create_card()
        self.create_title(card, "New Customer").pack(pady=(24, 6))
        self.create_subtitle(card, "Register a new customer profile").pack(pady=(0, 12))

        # Create form fields
        form = tk.Frame(card, bg=THEME["card"])
        form.pack(pady=6)
        form.grid_columnconfigure(0, minsize=130)
        form.grid_columnconfigure(1, minsize=260)
        fields = [
            ("Customer ID:", "customer_id"),
            ("Name:", "name"),
            ("Address:", "address"),
            ("Phone:", "phone"),
            ("Email:", "email"),
        ]

        self.entries = {}
        for row_index, (label_text, field_name) in enumerate(fields):
            tk.Label(
                form,
                text=label_text,
                font=("Segoe UI", 10),
                bg=THEME["card"],
                fg=THEME["muted"],
                anchor="e",
                width=14,
            ).grid(row=row_index, column=0, padx=(0, 10), pady=6, sticky="e")
            entry = tk.Entry(form, font=("Segoe UI", 11), bd=1, relief=tk.SOLID, width=28)
            entry.grid(row=row_index, column=1, pady=6, sticky="w", ipady=3)
            self.entries[field_name] = entry

        # Submit button
        self.create_button(
            card, "Register Customer", self.save_new_customer, style="success", width=22
        ).pack(pady=(16, 8))

        self.create_button(
            card, "Back to Dashboard", self.show_dashboard, style="secondary", width=22
        ).pack(pady=(0, 6))

    def save_new_customer(self):
        """Save new customer data to files with validation."""
        try:
            # Get all entry values
            customer_data = {
                field: entry.get().strip() for field, entry in self.entries.items()
            }

            # Validate data
            self.validate_customer_data(customer_data)

            # Check if customer ID already exists
            if customer_exists(customer_data["customer_id"]):
                raise ValidationError("Customer ID already exists")

            # Save to database
            add_customer(customer_data)

            logging.info(f"New customer registered: {customer_data['customer_id']}")
            messagebox.showinfo("Success", "Customer registered successfully!")
            self.show_dashboard()

        except ValidationError as e:
            logging.warning(f"Validation error: {str(e)}")
            messagebox.showerror("Validation Error", str(e))
        except Exception as e:
            logging.error(f"Error saving customer data: {str(e)}")
            messagebox.showerror("Error", f"Failed to save customer data: {str(e)}")

    def view_customers(self):
        """Display all registered customers with error handling."""
        try:
            self.clear_screen()
            self.set_background()

            card = self.create_card()
            self.create_title(card, "Registered Customers").pack(pady=(24, 6))
            self.create_subtitle(card, "All customer profiles").pack(pady=(0, 12))

            # Create a frame for the list
            frame = tk.Frame(card, bg=THEME["card"])
            frame.pack(pady=10, padx=20, fill=tk.BOTH, expand=True)

            # Create a text widget with scrollbar
            scrollbar = tk.Scrollbar(frame)
            scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

            text_widget = tk.Text(
                frame,
                height=14,
                width=60,
                font=("Segoe UI", 10),
                bg=THEME["bg"],
                fg=THEME["text"],
                bd=0,
            )
            text_widget.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
            text_widget.config(yscrollcommand=scrollbar.set)
            scrollbar.config(command=text_widget.yview)

            for row in list_customers():
                text_widget.insert(tk.END, f"ID: {row['customer_id']}\n")
                text_widget.insert(tk.END, f"Name: {row['name']}\n")
                text_widget.insert(tk.END, f"Address: {row['address']}\n")
                text_widget.insert(tk.END, f"Phone: {row['phone']}\n")
                text_widget.insert(tk.END, f"Email: {row['email']}\n")
                text_widget.insert(tk.END, "-" * 50 + "\n")

            text_widget.config(state=tk.DISABLED)
            logging.info("Customer list displayed successfully")

        except Exception as e:
            logging.error(f"Error displaying customers: {str(e)}")
            messagebox.showerror("Error", f"Failed to display customers: {str(e)}")

        # Back button
        self.create_button(
            card, "Back to Dashboard", self.show_dashboard, style="secondary", width=22
        ).pack(pady=(6, 10))

    def calculate_bill_amount(self, units: float) -> float:
        """Calculate bill amount based on slabs."""
        remaining = units
        total = 0.0
        for slab_units, rate in BILLING_SLABS:
            if remaining <= 0:
                break
            consume = min(remaining, slab_units)
            total += consume * rate
            remaining -= consume
        return round(total, 2)

    def ensure_output_dir(self, folder_name: str) -> str:
        path = os.path.join(os.getcwd(), folder_name)
        os.makedirs(path, exist_ok=True)
        return path

    def generate_invoice_pdf(self, bill_row, customer_row) -> str:
        output_dir = self.ensure_output_dir("invoices")
        filename = f"invoice_{bill_row['bill_id']}.pdf"
        file_path = os.path.join(output_dir, filename)

        pdf = canvas.Canvas(file_path)
        pdf.setTitle("Electric Bill Invoice")
        pdf.setFont("Helvetica-Bold", 16)
        pdf.drawString(50, 800, "Electric Bill Invoice")

        pdf.setFont("Helvetica", 12)
        pdf.drawString(50, 770, f"Invoice ID: {bill_row['bill_id']}")
        pdf.drawString(50, 750, f"Date: {bill_row['bill_date']}")
        pdf.drawString(50, 720, f"Customer ID: {customer_row['customer_id']}")
        pdf.drawString(50, 700, f"Name: {customer_row['name']}")
        pdf.drawString(50, 680, f"Address: {customer_row['address']}")
        pdf.drawString(50, 650, f"Units Consumed: {bill_row['units']}")
        pdf.drawString(50, 630, f"Amount Due: INR {bill_row['amount']}")
        pdf.drawString(50, 610, f"Status: {bill_row['status']}")
        pdf.drawString(50, 580, "-" * 70)
        pdf.drawString(50, 560, "Thank you for using EBMS.")
        pdf.save()
        return file_path

    def generate_receipt_pdf(self, receipt_id: int, bill_row, customer_row) -> str:
        output_dir = self.ensure_output_dir("receipts")
        filename = f"receipt_{receipt_id}.pdf"
        file_path = os.path.join(output_dir, filename)

        pdf = canvas.Canvas(file_path)
        pdf.setTitle("Payment Receipt")
        pdf.setFont("Helvetica-Bold", 16)
        pdf.drawString(50, 800, "Payment Receipt")

        pdf.setFont("Helvetica", 12)
        pdf.drawString(50, 770, f"Receipt ID: {receipt_id}")
        pdf.drawString(50, 750, f"Bill ID: {bill_row['bill_id']}")
        pdf.drawString(50, 730, f"Date: {datetime.datetime.now().strftime('%Y-%m-%d')}")
        pdf.drawString(50, 700, f"Customer ID: {customer_row['customer_id']}")
        pdf.drawString(50, 680, f"Name: {customer_row['name']}")
        pdf.drawString(50, 650, f"Amount Paid: INR {bill_row['amount']}")
        pdf.drawString(50, 620, "Status: PAID")
        pdf.drawString(50, 590, "-" * 70)
        pdf.drawString(50, 570, "Payment received. Thank you.")
        pdf.save()
        return file_path

    def show_generate_bill_form(self):
        """Display bill generation form."""
        self.clear_screen()
        self.set_background()

        card = self.create_card()
        self.create_title(card, "Generate Bill").pack(pady=(24, 6))
        self.create_subtitle(card, "Create a new bill for a customer").pack(pady=(0, 12))

        form = tk.Frame(card, bg=THEME["card"])
        form.pack(pady=6)
        form.grid_columnconfigure(0, minsize=130)
        form.grid_columnconfigure(1, minsize=260)
        self.bill_entries = {}
        fields = [
            ("Customer ID:", "customer_id"),
            ("Units Consumed:", "units"),
        ]
        for row_index, (label_text, field_name) in enumerate(fields):
            tk.Label(
                form,
                text=label_text,
                font=("Segoe UI", 10),
                bg=THEME["card"],
                fg=THEME["muted"],
                anchor="e",
                width=14,
            ).grid(row=row_index, column=0, padx=(0, 10), pady=6, sticky="e")
            entry = tk.Entry(form, font=("Segoe UI", 11), bd=1, relief=tk.SOLID, width=28)
            entry.grid(row=row_index, column=1, pady=6, sticky="w", ipady=3)
            self.bill_entries[field_name] = entry

        self.create_button(card, "Create Bill", self.save_bill, style="accent", width=22).pack(
            pady=(16, 8)
        )
        self.create_button(
            card, "Back to Dashboard", self.show_dashboard, style="secondary", width=22
        ).pack(pady=(0, 6))

    def save_bill(self):
        """Save a new bill for a customer."""
        try:
            customer_id = self.bill_entries["customer_id"].get().strip()
            units_text = self.bill_entries["units"].get().strip()

            if not customer_id or not units_text:
                raise ValidationError("All fields are required")

            if not customer_exists(customer_id):
                raise ValidationError("Customer ID not found")

            try:
                units = float(units_text)
            except ValueError as e:
                raise ValidationError("Units must be a number") from e

            if units < 0:
                raise ValidationError("Units cannot be negative")

            amount = self.calculate_bill_amount(units)
            bill_date = datetime.datetime.now().strftime("%Y-%m-%d")
            add_bill(customer_id, units, amount, bill_date)

            logging.info(
                f"Bill created for {customer_id}: units={units}, amount={amount}"
            )
            messagebox.showinfo(
                "Success",
                f"Bill generated. Amount: ₹{amount}",
            )
            self.show_dashboard()
        except ValidationError as e:
            logging.warning(f"Validation error: {str(e)}")
            messagebox.showerror("Validation Error", str(e))
        except Exception as e:
            logging.error(f"Error generating bill: {str(e)}")
            messagebox.showerror("Error", f"Failed to generate bill: {str(e)}")

    def view_bills(self):
        """Display bills with optional customer filter."""
        try:
            self.clear_screen()
            self.set_background()

            card = self.create_card(width=600, height=520)
            self.create_title(card, "Bills").pack(pady=(24, 6))
            self.create_subtitle(card, "All generated bills").pack(pady=(0, 12))

            frame = tk.Frame(card, bg=THEME["card"])
            frame.pack(pady=5)
            tk.Label(
                frame, text="Filter by Customer ID:", font=("Segoe UI", 10), bg=THEME["card"], fg=THEME["muted"]
            ).pack(side=tk.LEFT, padx=5)
            filter_entry = tk.Entry(frame, font=("Segoe UI", 11), bd=1, relief=tk.SOLID)
            filter_entry.pack(side=tk.LEFT)

            list_frame = tk.Frame(card, bg=THEME["card"], height=260, width=520)
            list_frame.pack(pady=10, padx=20)
            list_frame.pack_propagate(False)
            scrollbar = tk.Scrollbar(list_frame)
            scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

            text_widget = tk.Text(
                list_frame,
                height=12,
                width=68,
                font=("Segoe UI", 10),
                bg=THEME["bg"],
                fg=THEME["text"],
                bd=0,
            )
            text_widget.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
            text_widget.config(yscrollcommand=scrollbar.set)
            scrollbar.config(command=text_widget.yview)

            def render_bills():
                text_widget.config(state=tk.NORMAL)
                text_widget.delete("1.0", tk.END)
                customer_id = filter_entry.get().strip() or None
                rows = list_bills(customer_id)
                if not rows:
                    text_widget.insert(tk.END, "No bills found.\n")
                else:
                    for row in rows:
                        text_widget.insert(tk.END, f"Bill ID: {row['bill_id']}\n")
                        text_widget.insert(
                            tk.END, f"Customer: {row['customer_id']} - {row['name']}\n"
                        )
                        text_widget.insert(tk.END, f"Units: {row['units']}\n")
                        text_widget.insert(tk.END, f"Amount: ₹{row['amount']}\n")
                        text_widget.insert(tk.END, f"Date: {row['bill_date']}\n")
                        text_widget.insert(tk.END, f"Status: {row['status']}\n")
                        text_widget.insert(tk.END, "-" * 60 + "\n")
                text_widget.config(state=tk.DISABLED)

            self.create_button(card, "Apply Filter", render_bills, style="success", width=18).pack(
                pady=5
            )

            render_bills()

        except Exception as e:
            logging.error(f"Error displaying bills: {str(e)}")
            messagebox.showerror("Error", f"Failed to display bills: {str(e)}")

        self.create_button(
            card, "Back to Dashboard", self.show_dashboard, style="secondary", width=22
        ).pack(pady=(6, 10))

    def show_pay_bill_form(self):
        """Display bill payment form."""
        self.clear_screen()
        self.set_background()

        card = self.create_card()
        self.create_title(card, "Pay Bill").pack(pady=(24, 6))
        self.create_subtitle(card, "Record payment and generate receipt").pack(pady=(0, 12))

        form = tk.Frame(card, bg=THEME["card"])
        form.pack(pady=6)
        form.grid_columnconfigure(0, minsize=130)
        form.grid_columnconfigure(1, minsize=260)
        self.pay_entries = {}
        fields = [
            ("Bill ID:", "bill_id"),
        ]
        for row_index, (label_text, field_name) in enumerate(fields):
            tk.Label(
                form,
                text=label_text,
                font=("Segoe UI", 10),
                bg=THEME["card"],
                fg=THEME["muted"],
                anchor="e",
                width=14,
            ).grid(row=row_index, column=0, padx=(0, 10), pady=6, sticky="e")
            entry = tk.Entry(form, font=("Segoe UI", 11), bd=1, relief=tk.SOLID, width=28)
            entry.grid(row=row_index, column=1, pady=6, sticky="w", ipady=3)
            self.pay_entries[field_name] = entry

        self.create_button(
            card, "Pay and Generate Receipt", self.pay_bill, style="success", width=24
        ).pack(pady=(16, 8))

        self.create_button(
            card, "Back to Dashboard", self.show_dashboard, style="secondary", width=22
        ).pack(pady=(0, 6))

    def pay_bill(self):
        """Mark bill as paid and create receipt PDF."""
        try:
            bill_id_text = self.pay_entries["bill_id"].get().strip()
            if not bill_id_text:
                raise ValidationError("Bill ID is required")

            try:
                bill_id = int(bill_id_text)
            except ValueError as e:
                raise ValidationError("Bill ID must be a number") from e

            bill_row = get_bill(bill_id)
            if bill_row is None:
                raise ValidationError("Bill not found")

            if bill_row["status"] == "PAID":
                raise ValidationError("This bill is already paid")

            customer_row = get_customer(bill_row["customer_id"])
            if customer_row is None:
                raise ValidationError("Customer not found")

            mark_bill_paid(bill_id)
            receipt_date = datetime.datetime.now().strftime("%Y-%m-%d")
            receipt_id = add_receipt(
                bill_id,
                bill_row["customer_id"],
                float(bill_row["amount"]),
                receipt_date,
            )

            invoice_path = self.generate_invoice_pdf(bill_row, customer_row)
            receipt_path = self.generate_receipt_pdf(receipt_id, bill_row, customer_row)

            logging.info(
                f"Bill paid: bill_id={bill_id}, receipt_id={receipt_id}, invoice={invoice_path}"
            )
            messagebox.showinfo(
                "Success",
                "Payment recorded.\n"
                f"Invoice: {invoice_path}\n"
                f"Receipt: {receipt_path}",
            )
            self.show_dashboard()
        except ValidationError as e:
            logging.warning(f"Validation error: {str(e)}")
            messagebox.showerror("Validation Error", str(e))
        except Exception as e:
            logging.error(f"Error paying bill: {str(e)}")
            messagebox.showerror("Error", f"Failed to pay bill: {str(e)}")


if __name__ == "__main__":
    root = tk.Tk()
    app = ElectricBillManagement(root)
    root.mainloop()
