# Air Ticket Reservation System (Part 3)

## Setup
1. Make sure the `air_ticket` database from Part 2 exists in MySQL.
2. `pip install -r requirements.txt`
3. Open `app.py` and put your MySQL username/password in `DB_CONFIG`.
4. `python app.py`, then open http://127.0.0.1:5000

Note: login checks `password = md5(...)`. Users inserted in Part 2 have fake
passwords, so register a new customer/staff through the site to log in.

## Files
| File | What it does |
| --- | --- |
| app.py | Flask app: DB helpers, login checks, one route per use case |
| templates/base.html | Shared layout, navigation menu, error/flash messages |
| templates/_flights_table.html | Reusable table for flight search results |
| templates/index.html | Public home page + one-way / round-trip flight search |
| templates/login.html | Login form for customers and airline staff |
| templates/register_customer.html | Customer registration form |
| templates/register_staff.html | Airline staff registration form |
| templates/customer_home.html | Customer home: upcoming purchased flights + menu |
| templates/staff_home.html | Staff home: airline's flights in next 30 days + menu |
| templates/goodbye.html | Shown after logout |
