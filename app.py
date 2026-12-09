"""
Air Ticket Reservation System - Part 3 (Flask)

Run:  python app.py      then open http://127.0.0.1:5000
Edit DB_CONFIG below to match your own MySQL username/password.
"""
import hashlib
from datetime import date
from functools import wraps

import pymysql
from flask import Flask, flash, redirect, render_template, request, session, url_for

app = Flask(__name__)
app.secret_key = "change-this-to-any-random-string"

DB_CONFIG = {
    "host": "localhost",
    "user": "root",          # your MySQL username
    "password": "",          # your MySQL password
    "database": "air_ticket",
    "cursorclass": pymysql.cursors.DictCursor,
}

def get_db():
    return pymysql.connect(**DB_CONFIG)


def query(sql, params=(), one=False):
    """Run a SELECT with a prepared (parameterized) statement."""
    conn = get_db()
    try:
        with conn.cursor() as cur:
            cur.execute(sql, params)
            return cur.fetchone() if one else cur.fetchall()
    finally:
        conn.close()


def execute(sql, params=()):
    """Run an INSERT/UPDATE/DELETE with a prepared statement."""
    conn = get_db()
    try:
        with conn.cursor() as cur:
            cur.execute(sql, params)
        conn.commit()
    finally:
        conn.close()


def md5(text):
    return hashlib.md5(text.encode("utf-8")).hexdigest()


def customer_required(view):
    """Allow only logged-in customers; re-checks the DB, not just the session."""
    @wraps(view)
    def wrapped(*args, **kwargs):
        email = session.get("username")
        if session.get("role") != "customer" or not email:
            flash("Please log in as a customer first.")
            return redirect(url_for("login"))
        if not query("SELECT email FROM Customer WHERE email = %s", (email,), one=True):
            session.clear()
            flash("Your account could not be found. Please log in again.")
            return redirect(url_for("login"))
        return view(*args, **kwargs)
    return wrapped


def staff_required(view):
    """Allow only logged-in airline staff; airline is read from the DB."""
    @wraps(view)
    def wrapped(*args, **kwargs):
        username = session.get("username")
        if session.get("role") != "staff" or not username:
            flash("Please log in as airline staff first.")
            return redirect(url_for("login"))
        staff = query("SELECT airline_name FROM Airline_Staff WHERE as_username = %s",
                      (username,), one=True)
        if not staff:
            session.clear()
            flash("Only airline staff can do that.")
            return redirect(url_for("login"))
        kwargs["airline"] = staff["airline_name"]
        return view(*args, **kwargs)
    return wrapped


# Future flights from a source (city or airport code) to a destination on a date
SEARCH_SQL = """
    SELECT f.flight_number, f.airline_name, f.departure_airport, da.city AS dep_city,
           f.arrival_airport, aa.city AS arr_city, f.departure_date, f.departure_time,
           f.arrival_date, f.arrival_time, f.base_price, f.status
    FROM Flight f
    JOIN Airport da ON f.departure_airport = da.name
    JOIN Airport aa ON f.arrival_airport  = aa.name
    WHERE (da.name = %s OR da.city = %s)
      AND (aa.name = %s OR aa.city = %s)
      AND f.departure_date = %s
      AND TIMESTAMP(f.departure_date, f.departure_time) > NOW()
    ORDER BY f.departure_time
"""


def search_flights(source, dest, dep_date):
    return query(SEARCH_SQL, (source, source, dest, dest, dep_date))

@app.route("/")
def index():
    source = request.args.get("source", "").strip()
    dest = request.args.get("dest", "").strip()
    dep_date = request.args.get("dep_date", "").strip()
    ret_date = request.args.get("ret_date", "").strip()
    outbound = returning = None
    if source and dest and dep_date:
        outbound = search_flights(source, dest, dep_date)
        if ret_date:
            if ret_date < dep_date:
                flash("Return date must be on or after the departure date.")
            else:
                returning = search_flights(dest, source, ret_date)
    return render_template("index.html", outbound=outbound, returning=returning,
                           form=request.args)

@app.route("/register/customer", methods=["GET", "POST"])
def register_customer():
    if request.method == "POST":
        f = request.form
        if query("SELECT email FROM Customer WHERE email = %s", (f["email"],), one=True):
            flash("An account with that email already exists.")
            return render_template("register_customer.html", form=f)
        execute("""
            INSERT INTO Customer (email, name, password, building_num, street, city, state,
                                  phone_num, passport_num, passport_expiration,
                                  passport_country, date_of_birth)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)""",
            (f["email"], f["name"], md5(f["password"]), f["building_num"], f["street"],
             f["city"], f["state"], f["phone_num"], f["passport_num"],
             f["passport_expiration"] or None, f["passport_country"],
             f["date_of_birth"] or None))
        flash("Registration successful. Please log in.")
        return redirect(url_for("login"))
    return render_template("register_customer.html", form={})


@app.route("/register/staff", methods=["GET", "POST"])
def register_staff():
    airlines = query("SELECT airline_name FROM Airline ORDER BY airline_name")
    if request.method == "POST":
        f = request.form
        if query("SELECT as_username FROM Airline_Staff WHERE as_username = %s",
                 (f["username"],), one=True):
            flash("That username is already taken.")
            return render_template("register_staff.html", airlines=airlines, form=f)
        if not query("SELECT airline_name FROM Airline WHERE airline_name = %s",
                     (f["airline_name"],), one=True):
            flash("That airline does not exist.")
            return render_template("register_staff.html", airlines=airlines, form=f)
        execute("""
            INSERT INTO Airline_Staff (as_username, airline_name, email, password,
                                       f_name, l_name, date_of_birth)
            VALUES (%s, %s, %s, %s, %s, %s, %s)""",
            (f["username"], f["airline_name"], f["email"], md5(f["password"]),
             f["f_name"], f["l_name"], f["date_of_birth"]))
        if f.get("phone_number", "").strip():
            execute("INSERT INTO Staff_Phone (as_username, phone_number) VALUES (%s, %s)",
                    (f["username"], f["phone_number"].strip()))
        flash("Registration successful. Please log in.")
        return redirect(url_for("login"))
    return render_template("register_staff.html", airlines=airlines, form={})

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        role = request.form.get("role")
        username = request.form.get("username", "").strip()
        password = md5(request.form.get("password", ""))
        if role == "customer":
            user = query("SELECT email FROM Customer WHERE email = %s AND password = %s",
                         (username, password), one=True)
        elif role == "staff":
            user = query("SELECT as_username FROM Airline_Staff "
                         "WHERE as_username = %s AND password = %s",
                         (username, password), one=True)
        else:
            user = None
        if user:
            session.clear()
            session["username"] = username
            session["role"] = role
            return redirect(url_for("customer_home" if role == "customer" else "staff_home"))
        flash("Login failed: wrong username or password.")
    return render_template("login.html")


@app.route("/logout")
def logout():
    session.clear()
    return render_template("goodbye.html")


# ------------------------------------------------------------------
# Customer home: future flights the customer has purchased
# ------------------------------------------------------------------
@app.route("/customer/home")
@customer_required
def customer_home():
    customer = query("SELECT name FROM Customer WHERE email = %s",
                     (session["username"],), one=True)
    flights = query("""
        SELECT t.ticket_id, f.flight_number, f.airline_name, f.departure_airport,
               f.arrival_airport, f.departure_date, f.departure_time, f.status
        FROM Ticket t JOIN Flight f ON t.flight_number = f.flight_number
        WHERE t.email = %s
          AND TIMESTAMP(f.departure_date, f.departure_time) > NOW()
        ORDER BY f.departure_date, f.departure_time""", (session["username"],))
    return render_template("customer_home.html", name=customer["name"], flights=flights)


# ------------------------------------------------------------------
# Staff home: the airline's flights in the next 30 days
# ------------------------------------------------------------------
@app.route("/staff/home")
@staff_required
def staff_home(airline):
    flights = query("""
        SELECT flight_number, ap_id, departure_airport, arrival_airport,
               departure_date, departure_time, base_price, status
        FROM Flight
        WHERE airline_name = %s
          AND departure_date BETWEEN CURDATE() AND DATE_ADD(CURDATE(), INTERVAL 30 DAY)
        ORDER BY departure_date, departure_time""", (airline,))
    return render_template("staff_home.html", airline=airline, flights=flights)


if __name__ == "__main__":
    app.run(debug=True)
