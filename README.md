# Air Ticket Reservation System (Part 3)

## Setup
1. Have an `air_ticket` database (our is from Part 2 and exists in MySQL)
2. Open `app.py` and put your own MySQL username/password in `DB_CONFIG`.


## Files
| File | What it does |
| --- | --- |
| app.py | Flask app: DB helpers, login checks, one route per use case |
| templates/base.html | shared layout, nav bar |
| templates/_flights_table.html | reusable table for flight search results |
| templates/index.html | Public home page and one-way / round-trip flight search |
| templates/login.html | Login form for customers and airline staff |
| templates/register_customer.html | customer registration form |
| templates/register_staff.html | airline staff registration form |
| templates/customer_home.html | Customer home: upcoming purchased flights |
| templates/customer_flights.html | Customer's purchased flights with date and airport filters |
| templates/customer_reviews.html | Rate and comment on past flights |
| templates/purchase.html | ticket purchase form |
| templates/staff_home.html | Staff home: airline flights, customers, and status updates |
| templates/staff_airplanes.html | Add and view the airline's airplanes |
| templates/staff_create_flight.html | create a flight for the airline |
| templates/staff_ratings.html | View flight ratings and customer comments |
| templates/staff_reports.html | View ticket sales by date range and month |
| templates/goodbye.html | Shown after logout |


Work division
Arsema:
customer flight filters, ticket purchasing, and reviews staff flight filtering and status updates, airplane and flight creation, ratings, sales reports


Janae:
login and registration for customers and airline staff, logout, public flight search, customer and staff home page,