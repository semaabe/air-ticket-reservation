# Air Ticket Reservation System (Part 3)

## Setup
1. Have an `air_ticket` database (our is from Part 2 and exists in MySQL)
2. Open `app.py` and put your own MySQL username/password in `DB_CONFIG`.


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
