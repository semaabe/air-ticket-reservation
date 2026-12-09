# Air Ticket Reservation System (Part 3)

## Setup
1. In MySQL, create the database and load the data:
   `CREATE DATABASE air_ticket; USE air_ticket;`
   then run `2_create_tables.sql` and `3_insert_data.sql`.
2. Install packages: `pip install -r requirements.txt`
3. Set your MySQL password (skip if you have none):
   - PowerShell: `$env:DB_PASSWORD="yourpassword"`
4. Run `python app.py` and open http://127.0.0.1:5000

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
