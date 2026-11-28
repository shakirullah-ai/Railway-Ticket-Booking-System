
from datetime import datetime
import hashlib
import os
import random
import sqlite3
from tkinter import filedialog, messagebox
import customtkinter as ctk
from fpdf import FPDF
from PIL import Image
import qrcode

# Appearance Settings
ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")

# Keep database and generated files in the same folder as this script
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "railway.db")

conn = sqlite3.connect(DB_PATH)
cursor = conn.cursor()


def hash_password(password: str) -> str:
    return hashlib.sha256(password.encode("utf-8")).hexdigest()


def init_db():
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS users (
        username TEXT PRIMARY KEY,
        full_name TEXT,
        password TEXT,
        role TEXT
    )
    """)

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS trains (
        train_name TEXT PRIMARY KEY,
        departure_time TEXT,
        price INTEGER,
        routes TEXT
    )
    """)

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS bookings (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        ticket_id TEXT,
        booked_by TEXT,
        passenger_name TEXT,
        source TEXT,
        destination TEXT,
        train TEXT,
        date TEXT,
        seat TEXT,
        price INTEGER,
        payment_method TEXT,
        status TEXT
    )
    """)

    # Default admin account: admin / admin123
    cursor.execute("SELECT username FROM users WHERE username='admin'")
    if not cursor.fetchone():
        cursor.execute(
            "INSERT INTO users VALUES (?, ?, ?, ?)",
            ("admin", "System Administrator", hash_password("admin123"), "admin")
        )

    # Default train routes
    cursor.execute("SELECT COUNT(*) FROM trains")
    if cursor.fetchone()[0] == 0:
        default_trains = [
            ("Green Line", "08:00 AM", 2500, "Islamabad,Rawalpindi,Lahore,Multan,Karachi"),
            ("Tezgam", "10:00 AM", 2000, "Rawalpindi,Islamabad,Lahore,Multan,Karachi"),
            ("Karakoram Express", "02:00 PM", 1800, "Lahore,Multan,Karachi"),
            ("Khyber Mail", "06:30 PM", 2200, "Peshawar,Rawalpindi,Islamabad,Lahore,Multan,Karachi")
        ]
        cursor.executemany("INSERT INTO trains VALUES (?, ?, ?, ?)", default_trains)

    conn.commit()


init_db()

CITIES = [
    "Islamabad",
    "Lahore",
    "Karachi",
    "Peshawar",
    "Rawalpindi",
    "Multan"
]


class RailwaySystem:

    def __init__(self, root):
        self.root = root
        self.root.title("Railway Ticket Booking System")
        self.root.geometry("1000x720")

        self.current_user = None
        self.selected_seats = []
        self.seat_buttons = {}
        self.passenger_entries = {}
        self._active_qr_img = None

        self.main_frame = ctk.CTkFrame(self.root)
        self.main_frame.pack(fill="both", expand=True)

        self.role_selection_screen()

    def clear(self):
        for widget in self.main_frame.winfo_children():
            widget.destroy()

    def get_all_trains(self):
        cursor.execute("SELECT train_name, departure_time, price, routes FROM trains")
        return cursor.fetchall()

    def back_button(self, parent=None, target_fn=None):
        container = parent if parent is not None else self.main_frame
        cmd = target_fn if target_fn is not None else self.dashboard
        ctk.CTkButton(
            container,
            text="Back to Dashboard",
            fg_color="#475569",
            hover_color="#334155",
            command=cmd
        ).pack(pady=12)

    # =========================================================
    # ROLE SELECTION & ADMIN LOGIN (USER ENTERS DIRECTLY)
    # =========================================================
    def role_selection_screen(self):
        self.clear()
        self.current_user = None

        ctk.CTkLabel(
            self.main_frame,
            text="RAILWAY TICKET BOOKING SYSTEM",
            font=("Arial", 30, "bold")
        ).pack(pady=(65, 10))

        ctk.CTkLabel(
            self.main_frame,
            text="Open User Dashboard directly or sign in as Admin",
            font=("Arial", 15),
            text_color="#94a3b8"
        ).pack(pady=(0, 35))

        portal_frame = ctk.CTkFrame(self.main_frame, fg_color="transparent")
        portal_frame.pack(pady=10)

        admin_card = ctk.CTkFrame(portal_frame, width=300, height=270, corner_radius=14)
        admin_card.pack(side="left", padx=20, pady=10)
        admin_card.pack_propagate(False)

        ctk.CTkLabel(
            admin_card,
            text="ADMIN PORTAL",
            font=("Arial", 20, "bold"),
            text_color="#f59e0b"
        ).pack(pady=(35, 10))

        ctk.CTkLabel(
            admin_card,
            text="Manage trains, view all bookings,\nand monitor system revenue.",
            font=("Arial", 13),
            text_color="#cbd5e1"
        ).pack(pady=(0, 25))

        ctk.CTkButton(
            admin_card,
            text="Admin Login",
            width=210,
            height=44,
            font=("Arial", 14, "bold"),
            fg_color="#d97706",
            hover_color="#b45309",
            command=self.admin_login_screen
        ).pack(pady=10)

        user_card = ctk.CTkFrame(portal_frame, width=300, height=270, corner_radius=14)
        user_card.pack(side="left", padx=20, pady=10)
        user_card.pack_propagate(False)

        ctk.CTkLabel(
            user_card,
            text="USER PORTAL",
            font=("Arial", 20, "bold"),
            text_color="#38bdf8"
        ).pack(pady=(35, 10))

        ctk.CTkLabel(
            user_card,
            text="Instant dashboard access to search\ntrains, pick seats & pay easily.",
            font=("Arial", 13),
            text_color="#cbd5e1"
        ).pack(pady=(0, 25))

        ctk.CTkButton(
            user_card,
            text="User Dashboard",
            width=210,
            height=44,
            font=("Arial", 14, "bold"),
            fg_color="#2563eb",
            hover_color="#1d4ed8",
            command=self.enter_user_dashboard
        ).pack(pady=10)

        ctk.CTkButton(
            self.main_frame,
            text="Exit Application",
            width=180,
            height=38,
            fg_color="#dc2626",
            hover_color="#b91c1c",
            command=self.root.destroy
        ).pack(pady=(40, 10))

    def enter_user_dashboard(self):
        self.current_user = ("passenger", "Passenger", "user")
        self.dashboard()

    def admin_login_screen(self):
        self.clear()

        ctk.CTkLabel(
            self.main_frame,
            text="ADMIN LOGIN",
            font=("Arial", 28, "bold"),
            text_color="#f59e0b"
        ).pack(pady=(55, 8))

        ctk.CTkLabel(
            self.main_frame,
            text="Authorized Railway Administrators Only",
            font=("Arial", 14),
            text_color="#94a3b8"
        ).pack(pady=(0, 25))

        card = ctk.CTkFrame(self.main_frame, width=400, corner_radius=12)
        card.pack(pady=10, padx=20, ipadx=25, ipady=25)

        username_entry = ctk.CTkEntry(card, placeholder_text="Admin Username", width=300, height=38)
        username_entry.pack(pady=(20, 10))

        password_entry = ctk.CTkEntry(card, placeholder_text="Admin Password", show="*", width=300, height=38)
        password_entry.pack(pady=10)

        def do_admin_login():
            uname = username_entry.get().strip()
            pwd = password_entry.get().strip()

            if not uname or not pwd:
                messagebox.showerror("Error", "Please enter admin username and password.", parent=self.root)
                return

            cursor.execute(
                "SELECT username, full_name, role FROM users WHERE username=? AND password=? AND role='admin'",
                (uname, hash_password(pwd))
            )
            admin_user = cursor.fetchone()

            if admin_user:
                self.current_user = admin_user
                self.admin_dashboard()
            else:
                messagebox.showerror("Access Denied", "Invalid admin username or password.", parent=self.root)

        ctk.CTkButton(
            card,
            text="Login as Admin",
            width=300,
            height=40,
            font=("Arial", 14, "bold"),
            fg_color="#d97706",
            hover_color="#b45309",
            command=do_admin_login
        ).pack(pady=(15, 8))

        ctk.CTkButton(
            card,
            text="Back",
            width=300,
            height=36,
            fg_color="#475569",
            hover_color="#334155",
            command=self.role_selection_screen
        ).pack(pady=5)

    # =========================================================
    # EASY USER DASHBOARD
    # =========================================================
    def dashboard(self):
        self.clear()

        top_bar = ctk.CTkFrame(self.main_frame, fg_color="transparent")
        top_bar.pack(fill="x", padx=25, pady=(15, 0))

        ctk.CTkLabel(
            top_bar,
            text="PASSENGER DASHBOARD",
            font=("Arial", 16, "bold"),
            text_color="#38bdf8"
        ).pack(side="left")

        ctk.CTkButton(
            top_bar,
            text="Switch Portal",
            width=115,
            fg_color="#475569",
            hover_color="#334155",
            command=self.role_selection_screen
        ).pack(side="right")

        ctk.CTkLabel(
            self.main_frame,
            text="Where would you like to go today?",
            font=("Arial", 26, "bold")
        ).pack(pady=(25, 25))

        grid_menu = ctk.CTkFrame(self.main_frame, fg_color="transparent")
        grid_menu.pack(pady=10)

        quick_actions = [
            ("Search Trains", "Find routes & fares", "#0284c7", "#0369a1", self.search_trains_window, 0, 0),
            ("Book Tickets", "Pick seats & pay via QR/Card", "#16a34a", "#15803d", self.booking_window, 0, 1),
            ("My Bookings", "View trips & download PDF", "#2563eb", "#1d4ed8", self.my_bookings, 1, 0),
            ("Cancel Ticket", "Release booked seats", "#dc2626", "#b91c1c", self.cancel_ticket, 1, 1),
        ]

        for title, subtitle, color, hover, cmd, r, c in quick_actions:
            tile = ctk.CTkFrame(grid_menu, width=320, height=135, corner_radius=12)
            tile.grid(row=r, column=c, padx=15, pady=12)
            tile.grid_propagate(False)

            ctk.CTkLabel(tile, text=title, font=("Arial", 18, "bold")).pack(pady=(20, 4))
            ctk.CTkLabel(tile, text=subtitle, font=("Arial", 12), text_color="#94a3b8").pack(pady=(0, 10))
            ctk.CTkButton(
                tile,
                text="Open",
                width=150,
                height=34,
                fg_color=color,
                hover_color=hover,
                command=cmd
            ).pack()

        ctk.CTkButton(
            self.main_frame,
            text="View Full Train Schedule",
            width=260,
            height=38,
            fg_color="#334155",
            hover_color="#1e293b",
            command=self.train_schedule
        ).pack(pady=(15, 8))

        ctk.CTkButton(
            self.main_frame,
            text="Exit",
            width=150,
            height=34,
            fg_color="transparent",
            border_width=1,
            command=self.root.destroy
        ).pack(pady=5)

    # =========================================================
    # SEARCH TRAINS BY DEPARTURE & DESTINATION
    # =========================================================
    def search_trains_window(self):
        self.clear()

        ctk.CTkLabel(
            self.main_frame,
            text="SEARCH TRAINS BY ROUTE",
            font=("Arial", 24, "bold")
        ).pack(pady=(20, 10))

        filter_frame = ctk.CTkFrame(self.main_frame)
        filter_frame.pack(pady=10, padx=20)

        ctk.CTkLabel(filter_frame, text="From:").grid(row=0, column=0, padx=10, pady=12)
        src_box = ctk.CTkComboBox(filter_frame, values=CITIES, width=160)
        src_box.grid(row=0, column=1, padx=10, pady=12)
        src_box.set("Islamabad")

        ctk.CTkLabel(filter_frame, text="To:").grid(row=0, column=2, padx=10, pady=12)
        dst_box = ctk.CTkComboBox(filter_frame, values=CITIES, width=160)
        dst_box.grid(row=0, column=3, padx=10, pady=12)
        dst_box.set("Lahore")

        results_frame = ctk.CTkScrollableFrame(self.main_frame, width=820, height=360)
        results_frame.pack(pady=10, padx=20, fill="both", expand=True)

        def run_search():
            for w in results_frame.winfo_children():
                w.destroy()

            src = src_box.get()
            dst = dst_box.get()

            if src == dst:
                ctk.CTkLabel(
                    results_frame,
                    text="Departure and destination cities cannot be the same.",
                    text_color="#f87171"
                ).pack(pady=20)
                return

            matches = []
            for t_name, dep_time, price, routes_str in self.get_all_trains():
                stops = [s.strip() for s in routes_str.split(",")]
                if src in stops and dst in stops:
                    matches.append((t_name, dep_time, price, routes_str))

            if not matches:
                ctk.CTkLabel(
                    results_frame,
                    text=f"No trains found covering both {src} and {dst}.",
                    font=("Arial", 15)
                ).pack(pady=25)
                return

            for t_name, dep_time, price, routes_str in matches:
                row_card = ctk.CTkFrame(results_frame, fg_color="#1e293b", corner_radius=10)
                row_card.pack(fill="x", pady=8, padx=10)

                info = (
                    f"{t_name}   |   Departure: {dep_time}   |   Fare: Rs. {price} / seat\n"
                    f"Route Stops: {routes_str.replace(',', ' -> ')}"
                )
                ctk.CTkLabel(
                    row_card,
                    text=info,
                    font=("Arial", 14),
                    justify="left"
                ).pack(side="left", padx=15, pady=12)

                ctk.CTkButton(
                    row_card,
                    text="Book This Train",
                    width=140,
                    command=lambda tn=t_name, s=src, d=dst: self.booking_window(
                        preset_train=tn, preset_src=s, preset_dst=d
                    )
                ).pack(side="right", padx=15, pady=12)

        ctk.CTkButton(filter_frame, text="Search Trains", width=140, command=run_search).grid(
            row=0, column=4, padx=15, pady=12
        )

        run_search()
        self.back_button()

    # =========================================================
    # VISUAL SEAT-SELECTION LAYOUT & MULTIPLE PASSENGER BOOKING
    # =========================================================
    def booking_window(self, preset_train=None, preset_src=None, preset_dst=None):
        self.clear()
        self.selected_seats = []
        self.seat_buttons = {}
        self.passenger_entries = {}

        trains_data = self.get_all_trains()
        train_names = [t[0] for t in trains_data]
        train_prices = {t[0]: t[2] for t in trains_data}

        ctk.CTkLabel(
            self.main_frame,
            text="BOOK TICKETS - SELECT ROUTE & SEATS",
            font=("Arial", 23, "bold")
        ).pack(pady=(15, 10))

        trip_frame = ctk.CTkFrame(self.main_frame)
        trip_frame.pack(pady=5, padx=20, fill="x")

        ctk.CTkLabel(trip_frame, text="From:").grid(row=0, column=0, padx=8, pady=10)
        self.source = ctk.CTkComboBox(trip_frame, values=CITIES, width=140)
        self.source.grid(row=0, column=1, padx=8, pady=10)
        self.source.set(preset_src if preset_src else "Islamabad")

        ctk.CTkLabel(trip_frame, text="To:").grid(row=0, column=2, padx=8, pady=10)
        self.destination = ctk.CTkComboBox(trip_frame, values=CITIES, width=140)
        self.destination.grid(row=0, column=3, padx=8, pady=10)
        self.destination.set(preset_dst if preset_dst else "Lahore")

        ctk.CTkLabel(trip_frame, text="Train:").grid(row=0, column=4, padx=8, pady=10)
        self.train = ctk.CTkComboBox(trip_frame, values=train_names, width=165)
        self.train.grid(row=0, column=5, padx=8, pady=10)
        self.train.set(preset_train if preset_train in train_names else train_names[0])

        ctk.CTkLabel(trip_frame, text="Date:").grid(row=0, column=6, padx=8, pady=10)
        self.date = ctk.CTkEntry(trip_frame, placeholder_text="DD-MM-YYYY", width=130)
        self.date.grid(row=0, column=7, padx=8, pady=10)
        self.date.insert(0, datetime.today().strftime("%d-%m-%Y"))

        body_frame = ctk.CTkFrame(self.main_frame, fg_color="transparent")
        body_frame.pack(fill="both", expand=True, padx=20, pady=10)

        seat_panel = ctk.CTkFrame(body_frame, corner_radius=12)
        seat_panel.pack(side="left", fill="both", expand=True, padx=(0, 10))

        ctk.CTkLabel(
            seat_panel,
            text="COACH A - VISUAL SEAT MAP",
            font=("Arial", 16, "bold")
        ).pack(pady=(12, 5))

        legend_frame = ctk.CTkFrame(seat_panel, fg_color="transparent")
        legend_frame.pack(pady=5)
        ctk.CTkLabel(legend_frame, text="  Available  ", fg_color="#16a34a", corner_radius=5).pack(side="left", padx=6)
        ctk.CTkLabel(legend_frame, text="  Selected  ", fg_color="#2563eb", corner_radius=5).pack(side="left", padx=6)
        ctk.CTkLabel(legend_frame, text="  Booked  ", fg_color="#dc2626", corner_radius=5).pack(side="left", padx=6)

        grid_container = ctk.CTkFrame(seat_panel, fg_color="#1e293b", corner_radius=10)
        grid_container.pack(pady=10, padx=15, ipadx=10, ipady=10)

        pax_panel = ctk.CTkFrame(body_frame, width=380, corner_radius=12)
        pax_panel.pack(side="right", fill="both", padx=(10, 0))
        pax_panel.pack_propagate(False)

        ctk.CTkLabel(
            pax_panel,
            text="PASSENGER DETAILS",
            font=("Arial", 16, "bold")
        ).pack(pady=(12, 5))

        total_label = ctk.CTkLabel(
            pax_panel,
            text="Seats: None | Total: Rs. 0",
            font=("Arial", 13, "bold"),
            text_color="#38bdf8"
        )
        total_label.pack(pady=5)

        pax_scroll = ctk.CTkScrollableFrame(pax_panel, width=340, height=280)
        pax_scroll.pack(pady=8, padx=12, fill="both", expand=True)

        def refresh_passenger_inputs():
            for w in pax_scroll.winfo_children():
                w.destroy()
            self.passenger_entries.clear()

            if not self.selected_seats:
                ctk.CTkLabel(
                    pax_scroll,
                    text="Click one or more green seats on the\nleft to add passengers.",
                    text_color="#94a3b8"
                ).pack(pady=30)
            else:
                for idx, seat_code in enumerate(sorted(self.selected_seats, key=lambda s: int(s[1:]))):
                    row = ctk.CTkFrame(pax_scroll, fg_color="transparent")
                    row.pack(fill="x", pady=5)
                    ctk.CTkLabel(row, text=f"Seat {seat_code}:", width=70, anchor="w").pack(side="left")
                    ent = ctk.CTkEntry(row, placeholder_text=f"Passenger {idx + 1} Full Name", width=225)
                    ent.pack(side="right")
                    self.passenger_entries[seat_code] = ent

            unit_price = train_prices.get(self.train.get(), 2000)
            total_price = unit_price * len(self.selected_seats)
            seats_txt = ", ".join(sorted(self.selected_seats, key=lambda s: int(s[1:]))) or "None"
            total_label.configure(text=f"Seats: {seats_txt} | Total: Rs. {total_price}")

        def toggle_seat(seat_code):
            if seat_code in self.selected_seats:
                self.selected_seats.remove(seat_code)
                self.seat_buttons[seat_code].configure(fg_color="#16a34a", hover_color="#15803d")
            else:
                self.selected_seats.append(seat_code)
                self.seat_buttons[seat_code].configure(fg_color="#2563eb", hover_color="#1d4ed8")
            refresh_passenger_inputs()

        def load_seat_map():
            self.selected_seats.clear()
            for w in grid_container.winfo_children():
                w.destroy()
            self.seat_buttons.clear()

            selected_train = self.train.get()
            selected_date = self.date.get().strip().strip("`\"'")

            cursor.execute(
                "SELECT seat FROM bookings WHERE train=? AND date=? AND status='Paid'",
                (selected_train, selected_date)
            )
            booked_seats = {row[0] for row in cursor.fetchall()}

            seat_num = 1
            for r in range(5):
                for c in range(4):
                    code = f"A{seat_num}"
                    seat_num += 1
                    col_pos = c if c < 2 else c + 1

                    if code in booked_seats:
                        btn = ctk.CTkButton(
                            grid_container,
                            text=code,
                            width=70,
                            height=42,
                            fg_color="#dc2626",
                            state="disabled"
                        )
                    else:
                        btn = ctk.CTkButton(
                            grid_container,
                            text=code,
                            width=70,
                            height=42,
                            fg_color="#16a34a",
                            hover_color="#15803d",
                            command=lambda sc=code: toggle_seat(sc)
                        )
                    btn.grid(row=r, column=col_pos, padx=6, pady=6)
                    self.seat_buttons[code] = btn

                ctk.CTkLabel(grid_container, text="  ", width=25).grid(row=r, column=2)

            refresh_passenger_inputs()

        ctk.CTkButton(
            trip_frame,
            text="Refresh Seats",
            width=110,
            command=load_seat_map
        ).grid(row=0, column=8, padx=10, pady=10)

        def open_payment_view():
            src = self.source.get()
            dst = self.destination.get()
            trn = self.train.get()
            dt = self.date.get().strip().strip("`\"'")

            if src == dst:
                messagebox.showerror("Error", "Source and destination cannot be the same.", parent=self.root)
                return

            try:
                travel_date = datetime.strptime(dt, "%d-%m-%Y").date()
                if travel_date < datetime.today().date():
                    messagebox.showerror("Error", "Travel date cannot be in the past.", parent=self.root)
                    return
            except ValueError:
                messagebox.showerror("Error", "Enter date in DD-MM-YYYY format.", parent=self.root)
                return

            if not self.selected_seats:
                messagebox.showerror("Error", "Please select at least one seat.", parent=self.root)
                return

            passenger_list = []
            for seat_code, entry in self.passenger_entries.items():
                p_name = entry.get().strip()
                if not p_name:
                    messagebox.showerror("Error", f"Enter passenger name for seat {seat_code}.", parent=self.root)
                    return
                passenger_list.append((seat_code, p_name))

            for seat_code, _ in passenger_list:
                cursor.execute(
                    "SELECT id FROM bookings WHERE train=? AND date=? AND seat=? AND status='Paid'",
                    (trn, dt, seat_code)
                )
                if cursor.fetchone():
                    messagebox.showerror("Seat Unavailable", f"Seat {seat_code} was just booked. Refreshing map.", parent=self.root)
                    load_seat_map()
                    return

            unit_price = train_prices.get(trn, 2000)
            total_amount = unit_price * len(passenger_list)
            ticket_id = "RLY" + str(random.randint(10000, 99999))

            self.payment_screen(
                ticket_id=ticket_id,
                passenger_list=passenger_list,
                src=src,
                dst=dst,
                trn=trn,
                dt=dt,
                unit_price=unit_price,
                total_amount=total_amount,
                back_fn=lambda: self.booking_window(preset_train=trn, preset_src=src, preset_dst=dst)
            )

        ctk.CTkButton(
            pax_panel,
            text="Proceed to Payment",
            width=310,
            height=42,
            font=("Arial", 14, "bold"),
            fg_color="#16a34a",
            hover_color="#15803d",
            command=open_payment_view
        ).pack(pady=12)

        load_seat_map()
        self.back_button()

    # =========================================================
    # INLINE PAYMENT SCREEN (QR SCAN OR NUMBER ENTRY)
    # =========================================================
    def payment_screen(
        self, ticket_id, passenger_list, src, dst, trn, dt, unit_price, total_amount, back_fn
    ):
        self.clear()

        ctk.CTkLabel(
            self.main_frame,
            text="PAYMENT CHECKOUT",
            font=("Arial", 26, "bold")
        ).pack(pady=(20, 4))

        seats_display = ", ".join([f"{s} ({p})" for s, p in passenger_list])
        ctk.CTkLabel(
            self.main_frame,
            text=f"PNR: {ticket_id}  |  {trn} ({src} -> {dst})  |  Date: {dt}  |  {seats_display}",
            font=("Arial", 13),
            text_color="#94a3b8"
        ).pack()

        ctk.CTkLabel(
            self.main_frame,
            text=f"Total Amount: Rs. {total_amount}",
            font=("Arial", 20, "bold"),
            text_color="#34d399"
        ).pack(pady=(6, 14))

        mode_var = ctk.StringVar(value="qr")
        method_bar = ctk.CTkFrame(self.main_frame, fg_color="transparent")
        method_bar.pack(pady=4)

        pay_card = ctk.CTkFrame(self.main_frame, width=540, height=360, corner_radius=12)
        pay_card.pack(pady=10, padx=25, ipadx=20, ipady=10)
        pay_card.pack_propagate(False)

        qr_temp_path = os.path.join(BASE_DIR, f"_pay_qr_{ticket_id}.png")
        qr_img = qrcode.make(f"PAY|{ticket_id}|{trn}|{total_amount}|PKR")
        qr_img.save(qr_temp_path)
        self._active_qr_img = ctk.CTkImage(light_image=Image.open(qr_temp_path), size=(175, 175))

        def finalize_payment(method_label):
            try:
                for seat_code, p_name in passenger_list:
                    cursor.execute("""
                    INSERT INTO bookings (
                        ticket_id, booked_by, passenger_name, source, destination,
                        train, date, seat, price, payment_method, status
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """, (
                        ticket_id,
                        self.current_user[0],
                        p_name,
                        src,
                        dst,
                        trn,
                        dt,
                        seat_code,
                        unit_price,
                        method_label,
                        "Paid"
                    ))
                conn.commit()
            except sqlite3.Error as exc:
                messagebox.showerror("Database Error", f"Could not save booking:\n{exc}", parent=self.root)
                return
            finally:
                if os.path.exists(qr_temp_path):
                    os.remove(qr_temp_path)

            messagebox.showinfo(
                "Payment Successful",
                f"Paid Rs. {total_amount} via {method_label}.\n"
                f"Ticket ID (PNR): {ticket_id}",
                parent=self.root
            )
            self.my_bookings()

        def render_payment_mode():
            for w in pay_card.winfo_children():
                w.destroy()

            if mode_var.get() == "qr":
                qr_btn.configure(fg_color="#0284c7")
                num_btn.configure(fg_color="#334155")

                ctk.CTkLabel(
                    pay_card,
                    text="Scan QR Code to Pay",
                    font=("Arial", 15, "bold")
                ).pack(pady=(12, 6))

                ctk.CTkLabel(pay_card, image=self._active_qr_img, text="").pack(pady=4)

                ctk.CTkLabel(
                    pay_card,
                    text=f"Reference: {ticket_id}  •  Amount: Rs. {total_amount}",
                    font=("Arial", 12),
                    text_color="#94a3b8"
                ).pack(pady=(4, 10))

                ctk.CTkButton(
                    pay_card,
                    text="Confirm QR Payment",
                    width=240,
                    height=38,
                    fg_color="#16a34a",
                    hover_color="#15803d",
                    command=lambda: finalize_payment("QR Scan")
                ).pack(pady=4)
            else:
                num_btn.configure(fg_color="#2563eb")
                qr_btn.configure(fg_color="#334155")

                ctk.CTkLabel(
                    pay_card,
                    text="Enter Card / Wallet Account Number",
                    font=("Arial", 15, "bold")
                ).pack(pady=(22, 12))

                num_entry = ctk.CTkEntry(
                    pay_card,
                    placeholder_text="12 to 16 Digit Account or Card Number",
                    width=360,
                    height=40
                )
                num_entry.pack(pady=6)

                small_row = ctk.CTkFrame(pay_card, fg_color="transparent")
                small_row.pack(pady=6)

                exp_entry = ctk.CTkEntry(small_row, placeholder_text="MM/YY", width=172, height=38)
                exp_entry.pack(side="left", padx=8)

                pin_entry = ctk.CTkEntry(small_row, placeholder_text="CVV / PIN", show="*", width=172, height=38)
                pin_entry.pack(side="right", padx=8)

                def fill_sample():
                    num_entry.delete(0, "end")
                    num_entry.insert(0, "4532019988771234")
                    exp_entry.delete(0, "end")
                    exp_entry.insert(0, "12/29")
                    pin_entry.delete(0, "end")
                    pin_entry.insert(0, "123")

                def pay_with_number():
                    digits = "".join(ch for ch in num_entry.get() if ch.isdigit())
                    exp = exp_entry.get().strip()
                    pin = pin_entry.get().strip()

                    if len(digits) < 12 or len(digits) > 16:
                        messagebox.showerror("Invalid Number", "Enter a 12 to 16 digit card or account number.", parent=self.root)
                        return
                    if len(exp) < 4 or not pin.isdigit():
                        messagebox.showerror("Invalid Details", "Enter MM/YY expiry and numeric CVV/PIN.", parent=self.root)
                        return

                    finalize_payment(f"Number (•••• {digits[-4:]})")

                btn_row = ctk.CTkFrame(pay_card, fg_color="transparent")
                btn_row.pack(pady=(18, 6))

                ctk.CTkButton(
                    btn_row,
                    text="Fill Test Number",
                    width=140,
                    height=38,
                    fg_color="#475569",
                    hover_color="#334155",
                    command=fill_sample
                ).pack(side="left", padx=8)

                ctk.CTkButton(
                    btn_row,
                    text="Pay Now",
                    width=180,
                    height=38,
                    fg_color="#16a34a",
                    hover_color="#15803d",
                    command=pay_with_number
                ).pack(side="right", padx=8)

        qr_btn = ctk.CTkButton(
            method_bar,
            text="Pay by QR Scan",
            width=190,
            height=38,
            command=lambda: (mode_var.set("qr"), render_payment_mode())
        )
        qr_btn.pack(side="left", padx=8)

        num_btn = ctk.CTkButton(
            method_bar,
            text="Pay by Number",
            width=190,
            height=38,
            command=lambda: (mode_var.set("num"), render_payment_mode())
        )
        num_btn.pack(side="right", padx=8)

        render_payment_mode()

        ctk.CTkButton(
            self.main_frame,
            text="Back to Seat Selection",
            width=200,
            height=36,
            fg_color="#475569",
            hover_color="#334155",
            command=back_fn
        ).pack(pady=10)

    # =========================================================
    # PDF TICKET DOWNLOAD WITH QR CODE
    # =========================================================
    def download_pdf_ticket(self, ticket_id):
        cursor.execute("""
        SELECT ticket_id, booked_by, passenger_name, source, destination,
               train, date, seat, price, payment_method, status
        FROM bookings WHERE ticket_id=?
        """, (ticket_id,))
        rows = cursor.fetchall()

        if not rows:
            messagebox.showerror("Error", "Booking details not found.", parent=self.root)
            return

        save_path = filedialog.asksaveasfilename(
            parent=self.root,
            defaultextension=".pdf",
            initialfile=f"{ticket_id}_Ticket.pdf",
            filetypes=[("PDF Documents", "*.pdf")],
            title="Save Railway E-Ticket"
        )
        if not save_path:
            return

        first = rows[0]
        seats_str = ", ".join([r[7] for r in rows])
        total_fare = sum(r[8] for r in rows)
        pay_mode = first[9] or "Paid"

        qr_payload = (
            f"PNR:{first[0]} | Train:{first[5]} | Route:{first[3]}-{first[4]} | "
            f"Date:{first[6]} | Seats:{seats_str} | Status:{first[10]}"
        )
        qr_img = qrcode.make(qr_payload)
        temp_qr_path = os.path.join(BASE_DIR, f"_tmp_{ticket_id}.png")
        qr_img.save(temp_qr_path)

        try:
            pdf = FPDF()
            pdf.add_page()

            pdf.set_fill_color(30, 41, 59)
            pdf.rect(10, 10, 190, 28, "F")
            pdf.set_text_color(255, 255, 255)
            pdf.set_font("Helvetica", "B", 18)
            pdf.set_xy(15, 16)
            pdf.cell(0, 10, "RAILWAY E-TICKET", ln=True)
            pdf.set_font("Helvetica", "", 10)
            pdf.set_x(15)
            pdf.cell(0, 6, f"Electronic Reservation Slip   |   PNR / Ticket ID: {first[0]}", ln=True)

            pdf.set_text_color(20, 20, 20)
            pdf.set_xy(15, 48)
            pdf.set_font("Helvetica", "B", 13)
            pdf.cell(120, 8, f"Train: {first[5]}", ln=True)

            pdf.set_font("Helvetica", "", 11)
            pdf.set_x(15)
            pdf.cell(120, 7, f"Route: {first[3]}  --->  {first[4]}", ln=True)
            pdf.set_x(15)
            pdf.cell(120, 7, f"Travel Date: {first[6]}", ln=True)
            pdf.set_x(15)
            pdf.cell(120, 7, f"Payment: {pay_mode} ({first[10]})", ln=True)
            pdf.set_x(15)
            pdf.cell(120, 7, f"Total Paid: Rs. {total_fare}", ln=True)

            pdf.image(temp_qr_path, x=150, y=45, w=42, h=42)
            pdf.set_xy(150, 88)
            pdf.set_font("Helvetica", "I", 8)
            pdf.cell(42, 5, "Scan to Verify Ticket", align="C")

            pdf.set_xy(15, 102)
            pdf.set_font("Helvetica", "B", 12)
            pdf.cell(0, 8, "Passenger & Seat Manifest", ln=True)

            pdf.set_fill_color(226, 232, 240)
            pdf.set_font("Helvetica", "B", 10)
            pdf.set_x(15)
            pdf.cell(20, 8, "S.No", border=1, fill=True, align="C")
            pdf.cell(95, 8, "Passenger Name", border=1, fill=True)
            pdf.cell(30, 8, "Seat No", border=1, fill=True, align="C")
            pdf.cell(35, 8, "Fare (Rs.)", border=1, fill=True, align="R", ln=True)

            pdf.set_font("Helvetica", "", 10)
            for idx, r in enumerate(rows, start=1):
                pdf.set_x(15)
                pdf.cell(20, 8, str(idx), border=1, align="C")
                pdf.cell(95, 8, r[2], border=1)
                pdf.cell(30, 8, r[7], border=1, align="C")
                pdf.cell(35, 8, str(r[8]), border=1, align="R", ln=True)

            pdf.ln(10)
            pdf.set_font("Helvetica", "I", 9)
            pdf.set_x(15)
            pdf.cell(0, 6, "Note: Please carry a valid ID along with this e-ticket during travel.")

            pdf.output(save_path)
            messagebox.showinfo("PDF Saved", f"Ticket saved to:\n{save_path}", parent=self.root)
        finally:
            if os.path.exists(temp_qr_path):
                os.remove(temp_qr_path)

    # =========================================================
    # TRAIN SCHEDULE
    # =========================================================
    def train_schedule(self):
        self.clear()

        ctk.CTkLabel(
            self.main_frame,
            text="TRAIN SCHEDULE & FARES",
            font=("Arial", 25, "bold")
        ).pack(pady=20)

        scroll = ctk.CTkScrollableFrame(self.main_frame, width=820, height=400)
        scroll.pack(pady=10, padx=20, fill="both", expand=True)

        for t_name, dep_time, price, routes_str in self.get_all_trains():
            card = ctk.CTkFrame(scroll, fg_color="#1e293b", corner_radius=10)
            card.pack(fill="x", pady=8, padx=10)
            ctk.CTkLabel(
                card,
                text=(
                    f"{t_name}   |   Departure: {dep_time}   |   Ticket Fare: Rs. {price}\n"
                    f"Stops: {routes_str.replace(',', ' -> ')}"
                ),
                font=("Arial", 14),
                justify="left"
            ).pack(anchor="w", padx=15, pady=12)

        self.back_button()

    # =========================================================
    # MY BOOKINGS
    # =========================================================
    def my_bookings(self):
        self.clear()

        ctk.CTkLabel(
            self.main_frame,
            text="MY BOOKINGS",
            font=("Arial", 25, "bold")
        ).pack(pady=15)

        scroll_frame = ctk.CTkScrollableFrame(self.main_frame, width=860, height=440)
        scroll_frame.pack(pady=10, padx=20, fill="both", expand=True)

        cursor.execute("""
        SELECT ticket_id, passenger_name, source, destination, train, date, seat, price, payment_method, status
        FROM bookings
        ORDER BY id DESC
        """)
        rows = cursor.fetchall()

        if not rows:
            ctk.CTkLabel(scroll_frame, text="No bookings found.", font=("Arial", 16)).pack(pady=30)
        else:
            grouped = {}
            for r in rows:
                grouped.setdefault(r[0], []).append(r)

            for ticket_id, items in grouped.items():
                first = items[0]
                pax_summary = ", ".join([f"{it[1]} ({it[6]})" for it in items])
                total_price = sum(it[7] for it in items)
                pay_mode = first[8] or "Paid"
                statuses = {it[9] for it in items}
                status_str = "Paid" if "Paid" in statuses else "Cancelled"

                card = ctk.CTkFrame(scroll_frame, fg_color="#263746", corner_radius=10)
                card.pack(pady=8, padx=10, fill="x")

                info_text = (
                    f"Ticket ID (PNR): {ticket_id}   |   Status: {status_str}   |   Via: {pay_mode}\n"
                    f"Train: {first[4]}   |   Route: {first[2]} -> {first[3]}   |   Date: {first[5]}\n"
                    f"Passengers & Seats: {pax_summary}\n"
                    f"Total Paid: Rs. {total_price}"
                )

                ctk.CTkLabel(
                    card,
                    text=info_text,
                    font=("Arial", 14),
                    justify="left"
                ).pack(side="left", padx=15, pady=12)

                ctk.CTkButton(
                    card,
                    text="Download PDF + QR",
                    width=160,
                    fg_color="#0284c7",
                    hover_color="#0369a1",
                    command=lambda tid=ticket_id: self.download_pdf_ticket(tid)
                ).pack(side="right", padx=15, pady=12)

        self.back_button()

    # =========================================================
    # CANCEL TICKET
    # =========================================================
    def cancel_ticket(self):
        self.clear()

        ctk.CTkLabel(
            self.main_frame,
            text="CANCEL TICKET",
            font=("Arial", 25, "bold")
        ).pack(pady=20)

        ticket_entry = ctk.CTkEntry(
            self.main_frame,
            placeholder_text="Enter Ticket ID (e.g. RLY12345)",
            width=300
        )
        ticket_entry.pack(pady=10)

        def cancel():
            ticket_id = ticket_entry.get().strip().upper()
            cursor.execute("""
            UPDATE bookings
            SET status='Cancelled'
            WHERE ticket_id=? AND status='Paid'
            """, (ticket_id,))
            conn.commit()

            if cursor.rowcount > 0:
                messagebox.showinfo("Success", f"Ticket {ticket_id} cancelled and seats released!", parent=self.root)
            else:
                messagebox.showerror("Error", "Ticket not found or already cancelled.", parent=self.root)

        ctk.CTkButton(
            self.main_frame,
            text="Cancel Ticket",
            width=200,
            fg_color="#dc2626",
            hover_color="#b91c1c",
            command=cancel
        ).pack(pady=15)

        self.back_button()

    # =========================================================
    # ADMIN DASHBOARD
    # =========================================================
    def admin_dashboard(self):
        self.clear()

        top_bar = ctk.CTkFrame(self.main_frame, fg_color="transparent")
        top_bar.pack(fill="x", padx=25, pady=(15, 0))

        ctk.CTkLabel(
            top_bar,
            text="ADMIN CONTROL PANEL",
            font=("Arial", 22, "bold"),
            text_color="#f59e0b"
        ).pack(side="left")

        ctk.CTkButton(
            top_bar,
            text="Logout",
            width=90,
            fg_color="#dc2626",
            command=self.role_selection_screen
        ).pack(side="right")

        cursor.execute("SELECT COUNT(*), COALESCE(SUM(price), 0) FROM bookings WHERE status='Paid'")
        active_seats, total_revenue = cursor.fetchone()

        stats_frame = ctk.CTkFrame(self.main_frame)
        stats_frame.pack(fill="x", padx=25, pady=12)
        ctk.CTkLabel(
            stats_frame,
            text=f"Active Paid Seats: {active_seats}     |     Total Revenue: Rs. {total_revenue}",
            font=("Arial", 15, "bold"),
            text_color="#34d399"
        ).pack(pady=10)

        add_frame = ctk.CTkFrame(self.main_frame)
        add_frame.pack(fill="x", padx=25, pady=5)

        t_name_ent = ctk.CTkEntry(add_frame, placeholder_text="New Train Name", width=160)
        t_name_ent.pack(side="left", padx=6, pady=10)

        t_time_ent = ctk.CTkEntry(add_frame, placeholder_text="Time (09:00 PM)", width=130)
        t_time_ent.pack(side="left", padx=6, pady=10)

        t_price_ent = ctk.CTkEntry(add_frame, placeholder_text="Fare (Rs.)", width=100)
        t_price_ent.pack(side="left", padx=6, pady=10)

        t_routes_ent = ctk.CTkEntry(add_frame, placeholder_text="Cities (Islamabad,Lahore,Karachi)", width=260)
        t_routes_ent.pack(side="left", padx=6, pady=10)

        def add_train():
            name = t_name_ent.get().strip()
            dep = t_time_ent.get().strip()
            fare = t_price_ent.get().strip()
            routes = t_routes_ent.get().strip()

            if not name or not dep or not fare.isdigit() or not routes:
                messagebox.showerror("Error", "Enter train name, departure time, numeric fare, and comma-separated cities.", parent=self.root)
                return

            try:
                cursor.execute("INSERT INTO trains VALUES (?, ?, ?, ?)", (name, dep, int(fare), routes))
                conn.commit()
                messagebox.showinfo("Success", f"Train '{name}' added!", parent=self.root)
                self.admin_dashboard()
            except sqlite3.IntegrityError:
                messagebox.showerror("Error", "A train with that name already exists.", parent=self.root)

        ctk.CTkButton(add_frame, text="Add Train", width=110, command=add_train).pack(side="right", padx=10, pady=10)

        ctk.CTkLabel(self.main_frame, text="ALL SYSTEM BOOKINGS", font=("Arial", 16, "bold")).pack(pady=(10, 5))

        bookings_scroll = ctk.CTkScrollableFrame(self.main_frame, width=880, height=340)
        bookings_scroll.pack(fill="both", expand=True, padx=25, pady=(0, 15))

        cursor.execute("""
        SELECT id, ticket_id, booked_by, passenger_name, train, source, destination, date, seat, price, payment_method, status
        FROM bookings ORDER BY id DESC
        """)
        all_rows = cursor.fetchall()

        if not all_rows:
            ctk.CTkLabel(bookings_scroll, text="No bookings in database yet.").pack(pady=20)
        else:
            for row in all_rows:
                row_id, tid, user, pax, trn, src, dst, dt, seat, price, pay_mode, status = row
                card = ctk.CTkFrame(bookings_scroll, fg_color="#1e293b", corner_radius=8)
                card.pack(fill="x", pady=5, padx=8)

                lbl_text = (
                    f"[{tid}] {pax} | {trn}: {src}->{dst} | "
                    f"Date: {dt} | Seat: {seat} | Rs.{price} ({pay_mode or 'Paid'}) | {status}"
                )
                ctk.CTkLabel(card, text=lbl_text, font=("Arial", 13)).pack(side="left", padx=12, pady=8)

                if status == "Paid":
                    ctk.CTkButton(
                        card,
                        text="Cancel",
                        width=80,
                        fg_color="#dc2626",
                        command=lambda rid=row_id: self.admin_cancel_seat(rid)
                    ).pack(side="right", padx=10, pady=6)

    def admin_cancel_seat(self, row_id):
        cursor.execute("UPDATE bookings SET status='Cancelled' WHERE id=?", (row_id,))
        conn.commit()
        self.admin_dashboard()


# Run Application
root = ctk.CTk()
app = RailwaySystem(root)
try:
    root.mainloop()
finally:
    conn.close()