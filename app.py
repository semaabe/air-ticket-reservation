"""
Air Ticket Reservation System - Part 3 (Flask)

Run: python app.py, then open http://127.0.0.1:5000
Set DB_CONFIG to match the local MySQL installation.
"""
import hashlib
import uuid
from datetime import date, datetime, timedelta
from functools import wraps

import pymysql
from flask import Flask, flash, redirect, render_template, request, session, url_for

app = Flask(__name__)
app.secret_key = "something-very-secret"

DB_CONFIG = {
    "host": "127.0.0.1",
    "user": "root",
    "password": "",
    "database": "air_ticket",
    "cursorclass": pymysql.cursors.DictCursor,
}


def get_db():
    return pymysql.connect(**DB_CONFIG)


def query(sql, params=(), one=False):
    """Run a SELECT with a prepared statement."""
    conn = get_db()
    try:
        with conn.cursor() as cur:
            cur.execute(sql, params)
            return cur.fetchone() if one else cur.fetchall()
    finally:
        conn.close()


def execute(sql, params=()):
    """Run an INSERT, UPDATE, or DELETE with a prepared statement."""
    conn = get_db()
    try:
        with conn.cursor() as cur:
            cur.execute(sql, params)
            changed = cur.rowcount
        conn.commit()
        return changed
    finally:
        conn.close()


def md5(text):
    return hashlib.md5(text.encode("utf-8")).hexdigest()


def customer_required(view):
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


SEARCH_SQL = """
    SELECT f.flight_number, f.airline_name, f.departure_airport, da.dep_city,
           f.arrival_airport, aa.arr_city, f.departure_date, f.departure_time,
           f.arrival_date, f.arrival_time, f.base_price, f.status
    FROM Flight f
    NATURAL JOIN (SELECT name AS departure_airport, city AS dep_city FROM Airport) da
    NATURAL JOIN (SELECT name AS arrival_airport, city AS arr_city FROM Airport) aa
    WHERE (f.departure_airport = %s OR da.dep_city = %s)
      AND (f.arrival_airport = %s OR aa.arr_city = %s)
      AND f.departure_date = %s AND TIMESTAMP(f.departure_date, f.departure_time) > NOW()
    ORDER BY f.departure_time
"""


def search_flights(source, dest, dep_date):
    return query(SEARCH_SQL, (source, source, dest, dest, dep_date))


def valid_date(value):
    if not value:
        return True
    try:
        date.fromisoformat(value)
        return True
    except ValueError:
        return False


def staff_flight_rows(airline, start_date="", end_date="", source="", dest=""):
    conditions = ["f.airline_name = %s"]
    params = [airline]
    if start_date or end_date:
        conditions.append("f.departure_date BETWEEN %s AND %s")
        params.extend([start_date or "1000-01-01", end_date or "9999-12-31"])
    else:
        conditions.append(
            "f.departure_date BETWEEN CURDATE() AND DATE_ADD(CURDATE(), INTERVAL 30 DAY)"
        )
        conditions.append(
            "TIMESTAMP(f.departure_date, f.departure_time) > NOW()"
        )
    if source:
        conditions.append("(f.departure_airport = %s OR da.dep_city = %s)")
        params.extend([source, source])
    if dest:
        conditions.append("(f.arrival_airport = %s OR aa.arr_city = %s)")
        params.extend([dest, dest])
    return query(f"""
        SELECT f.flight_number, f.ap_id, f.departure_airport, da.dep_city,
               f.arrival_airport, aa.arr_city, f.departure_date, f.departure_time,
               f.arrival_date, f.arrival_time, f.base_price, f.status,
               GROUP_CONCAT(DISTINCT email ORDER BY email SEPARATOR ', ') customers
        FROM Flight f NATURAL LEFT JOIN Ticket t NATURAL LEFT JOIN Customer c
        NATURAL JOIN (SELECT name AS departure_airport, city AS dep_city FROM Airport) da
        NATURAL JOIN (SELECT name AS arrival_airport, city AS arr_city FROM Airport) aa
        WHERE {" AND ".join(conditions)}
        GROUP BY f.flight_number, f.ap_id, f.departure_airport, da.dep_city,
                 f.arrival_airport, aa.arr_city, f.departure_date, f.departure_time,
                 f.arrival_date, f.arrival_time, f.base_price, f.status
        ORDER BY f.departure_date, f.departure_time
    """, tuple(params))


def buy_ticket(email, airline, flight_number, card_type, card_num, card_name,
               expiration_date):
    """Check capacity and create a ticket in one database transaction."""
    conn = get_db()
    try:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT seat_num FROM Flight NATURAL JOIN Airplane
                WHERE airline_name = %s AND flight_number = %s
                  AND TIMESTAMP(departure_date, departure_time) > NOW()
                FOR UPDATE
            """, (airline, flight_number))
            flight = cur.fetchone()
            if not flight:
                conn.rollback()
                return False, "That future flight could not be found."
            cur.execute("""
                SELECT COUNT(*) sold FROM Ticket
                WHERE airline_name = %s AND flight_number = %s
            """, (airline, flight_number))
            if cur.fetchone()["sold"] >= flight["seat_num"]:
                conn.rollback()
                return False, "This flight is full."
            cur.execute("""
                INSERT INTO Ticket (ticket_id, email, airline_name, flight_number,
                    card_type, card_num, card_name, expiration_date, purchase_date, purchase_time)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, CURDATE(), CURTIME())
            """, (uuid.uuid4().hex[:20], email, airline, flight_number, card_type,
                  card_num, card_name, expiration_date))
        conn.commit()
        return True, "Ticket purchased successfully."
    finally:
        conn.close()


@app.route("/")
def index():
    source = request.args.get("source", "").strip()
    dest = request.args.get("dest", "").strip()
    dep_date = request.args.get("dep_date", "").strip()
    ret_date = request.args.get("ret_date", "").strip()
    if not (source and dest and dep_date):
        return render_template("index.html", outbound=None, returning=None, form=request.args)
    if not valid_date(dep_date) or not valid_date(ret_date):
        flash("Enter valid departure and return dates.")
        return render_template("index.html", outbound=None, returning=None, form=request.args)
    if ret_date and date.fromisoformat(ret_date) < date.fromisoformat(dep_date):
        flash("Return date must be on or after the departure date.")
        return render_template("index.html", outbound=None, returning=None, form=request.args)

    outbound = search_flights(source, dest, dep_date)
    returning = search_flights(dest, source, ret_date) if ret_date else None
    return render_template("index.html", outbound=outbound, returning=returning, form=request.args)


@app.route("/register/customer", methods=["GET", "POST"])
def register_customer():
    if request.method != "POST":
        return render_template("register_customer.html", form={})
    
    f = request.form

    if query("SELECT email FROM Customer WHERE email = %s", (f["email"],), one=True):
        flash("An account with that email already exists.")
        return render_template("register_customer.html", form=f)
    
    execute("""
        INSERT INTO Customer (email, name, password, building_num, street, city, state,
                              phone_num, passport_num, passport_expiration,
                              passport_country, date_of_birth)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
    """, (f["email"], f["name"], md5(f["password"]), f["building_num"],
          f["street"], f["city"], f["state"], f["phone_num"], f["passport_num"],
          f["passport_expiration"] or None, f["passport_country"],
          f["date_of_birth"] or None))
    
    flash("Registration successful. Please log in.")
    return redirect(url_for("login"))


@app.route("/register/staff", methods=["GET", "POST"])
def register_staff():
    airlines = query("SELECT airline_name FROM Airline ORDER BY airline_name")

    if request.method != "POST":
        return render_template("register_staff.html", airlines=airlines, form={})
    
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
        VALUES (%s, %s, %s, %s, %s, %s, %s)
    """, (f["username"], f["airline_name"], f["email"], md5(f["password"]),
          f["f_name"], f["l_name"], f["date_of_birth"]))
    phone = f.get("phone_number", "").strip()

    if phone:
        execute("INSERT INTO Staff_Phone (as_username, phone_number) VALUES (%s, %s)",
                (f["username"], phone))
        
    flash("Registration successful. Please log in.")
    return redirect(url_for("login"))


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method != "POST":
        return render_template("login.html")
    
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

    if not user:
        flash("Login failed: wrong username or password.")
        return render_template("login.html")
    
    session.clear()
    session["username"] = username
    session["role"] = role
    return redirect(url_for("customer_home" if role == "customer" else "staff_home"))


@app.route("/logout")
def logout():
    session.clear()
    return render_template("goodbye.html")


@app.route("/customer/home")
@customer_required
def customer_home():
    customer = query("SELECT name FROM Customer WHERE email = %s",
                     (session["username"],), one=True)
    
    flights = query("""
        SELECT ticket_id, flight_number, airline_name, departure_airport,
               arrival_airport, departure_date, departure_time, status
        FROM Ticket NATURAL JOIN Flight
        WHERE email = %s AND TIMESTAMP(departure_date, departure_time) > NOW()
        ORDER BY departure_date, departure_time
    """, (session["username"],))

    return render_template("customer_home.html", name=customer["name"], flights=flights)


@app.route("/customer/flights")
@customer_required
def customer_flights():
    form = request.args
    start_date = form.get("start_date", "").strip()
    end_date = form.get("end_date", "").strip()
    source = form.get("source", "").strip()
    dest = form.get("dest", "").strip()

    if (not valid_date(start_date) or not valid_date(end_date)
            or (start_date and end_date and start_date > end_date)):
        flash("Enter a valid date range.")
        return render_template("customer_flights.html", flights=[], form=form)

    conditions = ["email = %s"]
    params = [session["username"]]

    if start_date or end_date:
        conditions.append("f.departure_date BETWEEN %s AND %s")
        params.extend([start_date or "1000-01-01", end_date or "9999-12-31"])
    else:
        conditions.append("TIMESTAMP(f.departure_date, f.departure_time) > NOW()")
        
    if source:
        conditions.append("(f.departure_airport = %s OR da.dep_city = %s)")
        params.extend([source, source])
    if dest:
        conditions.append("(f.arrival_airport = %s OR aa.arr_city = %s)")
        params.extend([dest, dest])

    flights = query(f"""
        SELECT t.ticket_id, f.flight_number, f.airline_name,
               f.departure_airport, da.dep_city,
               f.arrival_airport, aa.arr_city,
               f.departure_date, f.departure_time, f.status
        FROM Ticket t NATURAL JOIN Flight f
        NATURAL JOIN (SELECT name AS departure_airport, city AS dep_city FROM Airport) da
        NATURAL JOIN (SELECT name AS arrival_airport, city AS arr_city FROM Airport) aa
        WHERE {" AND ".join(conditions)}
        ORDER BY f.departure_date, f.departure_time
    """, tuple(params))
    return render_template("customer_flights.html", flights=flights, form=form)


@app.route("/customer/purchase", methods=["GET", "POST"])
@customer_required
def customer_purchase():
    airline = request.values.get("airline_name", "")
    flight_number = request.values.get("flight_number", "")
    if request.method == "GET":
        flight = query("""
            SELECT f.flight_number, f.airline_name, f.departure_airport, f.arrival_airport, f.departure_date, f.departure_time,
                   f.base_price
            FROM Flight f
            WHERE f.airline_name = %s AND f.flight_number = %s
              AND TIMESTAMP(f.departure_date, f.departure_time) > NOW()
        """, (airline, flight_number), one=True)
        if not flight:
            flash("That future flight could not be found.")
            return redirect(url_for("index"))
        return render_template("purchase.html", flight=flight)

    card_type = request.form.get("card_type", "").strip().lower()
    card_num = request.form.get("card_num", "").replace(" ", "").replace("-", "")
    card_name = request.form.get("card_name", "").strip()
    try:
        expiration = date.fromisoformat(request.form.get("expiration_date", ""))
    except ValueError:
        expiration = date.min
    if (card_type not in ("credit", "debit") or not card_num.isdigit()
            or len(card_num) > 19 or not card_name or expiration < date.today()):
        flash("Enter valid payment details.")
        return redirect(url_for("index"))
    success, message = buy_ticket(session["username"], airline, flight_number,
                                  card_type, card_num, card_name, expiration)
    flash(message)
    return redirect(url_for("customer_home" if success else "index"))


@app.route("/customer/reviews", methods=["GET", "POST"])
@customer_required
def customer_reviews():
    if request.method == "POST":
        email = session["username"]
        flight_number = request.form.get("flight_number", "")
        comment = request.form.get("comment", "").strip()
        try:
            rating = int(request.form.get("rating", ""))
        except ValueError:
            rating = 0
        if rating < 1 or rating > 5:
            flash("Choose a rating from 1 to 5.")
        elif len(comment) > 500:
            flash("Comments must be 500 characters or fewer.")
        elif not query("""
            SELECT ticket_id FROM Ticket NATURAL JOIN Flight
            WHERE email = %s AND flight_number = %s
              AND TIMESTAMP(arrival_date, arrival_time) < NOW()
        """, (email, flight_number), one=True):
            flash("You can only review a past flight you purchased.")
        elif query("SELECT email FROM Reviews WHERE email = %s AND flight_number = %s",
                   (email, flight_number), one=True):
            flash("You have already reviewed this flight.")
        else:
            execute("INSERT INTO Reviews (email, flight_number, rating, comment) "
                    "VALUES (%s, %s, %s, %s)", (email, flight_number, rating, comment))
            flash("Your review was saved.")
            return redirect(url_for("customer_reviews"))

    flights = query("""
        SELECT DISTINCT flight_number, airline_name, departure_airport,
               arrival_airport, departure_date, departure_time, rating, comment
        FROM Ticket NATURAL JOIN Flight NATURAL LEFT JOIN Reviews
        WHERE email = %s AND TIMESTAMP(arrival_date, arrival_time) < NOW()
        ORDER BY departure_date DESC, departure_time DESC
    """, (session["username"],))
    return render_template("customer_reviews.html", flights=flights)


@app.route("/staff/home")
@staff_required
def staff_home(airline):
    form = request.args
    start_date = form.get("start_date", "").strip()
    end_date = form.get("end_date", "").strip()
    source = form.get("source", "").strip()
    dest = form.get("dest", "").strip()
    valid_range = (valid_date(start_date) and valid_date(end_date)
                   and (not start_date or not end_date or start_date <= end_date))
    if valid_range:
        flights = staff_flight_rows(airline, start_date, end_date, source, dest)
    else:
        flights = []
        flash("Enter a valid date range.")
    return render_template("staff_home.html", airline=airline, flights=flights, form=form)


@app.route("/staff/status", methods=["POST"])
@staff_required
def staff_change_status(airline):
    flight_number = request.form.get("flight_number", "")
    status = request.form.get("status", "")
    if status not in ("on-time", "delayed"):
        flash("Choose on-time or delayed.")
    else:
        changed = execute("""
            UPDATE Flight SET status = %s
            WHERE flight_number = %s AND airline_name = %s
        """, (status, flight_number, airline))
        flash("Flight status updated." if changed else
              "No change was made; the flight may not exist or already have that status.")
    return redirect(url_for("staff_home"))


@app.route("/staff/airplanes", methods=["GET", "POST"])
@staff_required
def staff_airplanes(airline):
    if request.method == "POST":
        ap_id = request.form.get("ap_id", "").strip()
        manufacturer = request.form.get("manufacturer", "").strip()
        try:
            seat_num = int(request.form.get("seat_num", ""))
            age = int(request.form["age"]) if request.form.get("age") else None
        except ValueError:
            flash("Enter a valid seat count and age.")
            return redirect(url_for("staff_airplanes"))
        if not ap_id or seat_num < 1 or (age is not None and age < 0):
            flash("Enter a valid airplane ID, seat count, and age.")
            return redirect(url_for("staff_airplanes"))
        execute("""
            INSERT INTO Airplane (ap_id, airline_name, seat_num, manufacturer, age)
            VALUES (%s, %s, %s, %s, %s)
        """, (ap_id, airline, seat_num, manufacturer or None, age))
        flash("Airplane added.")
        return redirect(url_for("staff_airplanes"))

    airplanes = query("""
        SELECT ap_id, seat_num, manufacturer, age
        FROM Airplane WHERE airline_name = %s ORDER BY ap_id
    """, (airline,))
    return render_template("staff_airplanes.html", airline=airline,
                           airplanes=airplanes, form={})


@app.route("/staff/flights/new", methods=["GET", "POST"])
@staff_required
def staff_create_flight(airline):
    airports = query("SELECT name, city FROM Airport ORDER BY city, name")
    airplanes = query("SELECT ap_id FROM Airplane WHERE airline_name = %s ORDER BY ap_id",
                      (airline,))
    if request.method != "POST":
        return render_template("staff_create_flight.html", airports=airports,
                               airplanes=airplanes, form={})

    f = request.form
    try:
        departure = datetime.strptime(f["departure_date"] + " " + f["departure_time"],
                                      "%Y-%m-%d %H:%M")
        arrival = datetime.strptime(f["arrival_date"] + " " + f["arrival_time"],
                                    "%Y-%m-%d %H:%M")
        price = float(f["base_price"])
    except (KeyError, ValueError):
        flash("Enter valid dates, times, and price.")
        return render_template("staff_create_flight.html", airports=airports,
                               airplanes=airplanes, form=f)
    if (not f.get("flight_number", "").strip() or len(f["flight_number"]) > 10
            or departure <= datetime.now() or arrival <= departure or price < 0):
        flash("Enter a valid flight number, time, and price.")
        return render_template("staff_create_flight.html", airports=airports,
                               airplanes=airplanes, form=f)
    if not query("SELECT ap_id FROM Airplane WHERE ap_id = %s AND airline_name = %s",
                 (f.get("ap_id"), airline), one=True):
        flash("Choose an airplane owned by your airline.")
        return render_template("staff_create_flight.html", airports=airports,
                               airplanes=airplanes, form=f)
    execute("""
        INSERT INTO Flight (flight_number, airline_name, ap_id, departure_airport,
            arrival_airport, departure_date, departure_time, arrival_date,
            arrival_time, base_price, status)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, 'on-time')
    """, (f["flight_number"].strip(), airline, f["ap_id"], f["departure_airport"],
          f["arrival_airport"], f["departure_date"], f["departure_time"],
          f["arrival_date"], f["arrival_time"], price))
    flash("Flight created.")
    return redirect(url_for("staff_home"))


@app.route("/staff/ratings")
@staff_required
def staff_ratings(airline):
    ratings = query("""
        SELECT flight_number, departure_date, departure_time,
               average_rating, email, rating, comment
        FROM Flight NATURAL LEFT JOIN (
            SELECT flight_number, AVG(rating) average_rating
            FROM Reviews GROUP BY flight_number
        ) averages NATURAL LEFT JOIN Reviews
        WHERE airline_name = %s
        ORDER BY departure_date DESC, departure_time DESC, email
    """, (airline,))
    return render_template("staff_ratings.html", airline=airline, ratings=ratings)


@app.route("/staff/reports")
@staff_required
def staff_reports(airline):
    period = request.args.get("period", "month")
    today = date.today()
    valid_range = True
    if period == "year":
        start_date = date(today.year - 1, 1, 1)
        end_date = date(today.year - 1, 12, 31)
    elif period == "custom":
        try:
            start_date = date.fromisoformat(request.args.get("start_date", ""))
            end_date = date.fromisoformat(request.args.get("end_date", ""))
        except ValueError:
            flash("Choose a valid start and end date.")
            start_date = end_date = today
            valid_range = False
    else:
        first_this_month = today.replace(day=1)
        end_date = first_this_month - timedelta(days=1)
        start_date = end_date.replace(day=1)
        period = "month"
    if start_date > end_date:
        flash("Start date must be on or before end date.")
        valid_range = False
    if valid_range:
        totals = query("""
            SELECT COUNT(*) AS tickets_sold
            FROM Ticket
            WHERE airline_name = %s AND purchase_date BETWEEN %s AND %s
        """, (airline, start_date, end_date), one=True)
        months = query("""
            SELECT DATE_FORMAT(purchase_date, '%%Y-%%m') AS month,
                   COUNT(*) AS tickets_sold
            FROM Ticket
            WHERE airline_name = %s AND purchase_date BETWEEN %s AND %s
            GROUP BY DATE_FORMAT(purchase_date, '%%Y-%%m')
            ORDER BY month
        """, (airline, start_date, end_date))
    else:
        totals = {"tickets_sold": 0}
        months = []
    return render_template("staff_reports.html", airline=airline, totals=totals,
                           months=months, period=period,
                           start_date=start_date.isoformat(),
                           end_date=end_date.isoformat())


if __name__ == "__main__":
    app.run(debug=True)
