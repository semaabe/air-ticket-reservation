USE air_ticket;

INSERT IGNORE INTO Airline (airline_name)
VALUES ('Quillstone Air');

INSERT IGNORE INTO Airport (name, city, country, type) VALUES
    ('BOS', 'Boston', 'USA', 'both'),
    ('JFK', 'New York', 'USA', 'both');

INSERT IGNORE INTO Airplane (ap_id, airline_name, seat_num, manufacturer, age) VALUES
    ('QUILL-2', 'Quillstone Air', 100, 'Fablewing Works', 3),
    ('QUILL-3', 'Quillstone Air', 80, 'Fablewing Works', 5);

INSERT IGNORE INTO Airline_Staff (
    as_username, airline_name, email, password, f_name, l_name, date_of_birth
) VALUES (
    'nolan.reeve', 'Quillstone Air', 'nolan.reeve@example.test',
    'a0249e5199bdc9b5facbef7fb8956757', 'Nolan', 'Reeve', '1990-01-01'
);

INSERT IGNORE INTO Staff_Phone (as_username, phone_number) VALUES
    ('nolan.reeve', '555-0141'),
    ('nolan.reeve', '555-0142');

INSERT IGNORE INTO Customer (
    email, name, password, building_num, street, city, state, phone_num,
    passport_num, passport_expiration, passport_country, date_of_birth
) VALUES
    ('mira.vale@example.test', 'Mira Vale',
     'a0249e5199bdc9b5facbef7fb8956757', '1', 'Tanglewood Road', 'Boston', 'MA',
     '555-0111', 'QST-2051', DATE_ADD(CURDATE(), INTERVAL 4 YEAR), 'USA', '1990-01-01'),
    ('oren.finch@example.test', 'Oren Finch',
     'a0249e5199bdc9b5facbef7fb8956757', '2', 'Willowmere Lane', 'New York', 'NY',
     '555-0112', 'QST-2052', DATE_ADD(CURDATE(), INTERVAL 4 YEAR), 'USA', '1988-03-04'),
    ('lena.moss@example.test', 'Lena Moss',
     'a0249e5199bdc9b5facbef7fb8956757', '3', 'Bracken Hill', 'Boston', 'MA',
     '555-0113', 'QST-2053', DATE_ADD(CURDATE(), INTERVAL 4 YEAR), 'USA', '1992-11-12');

INSERT IGNORE INTO Flight (
    flight_number, airline_name, ap_id, departure_airport, arrival_airport,
    departure_date, departure_time, arrival_date, arrival_time, base_price, status
) VALUES
    ('QW101', 'Quillstone Air', 'QUILL-2', 'BOS', 'JFK',
     DATE_ADD(CURDATE(), INTERVAL 1 DAY), '09:00:00',
     DATE_ADD(CURDATE(), INTERVAL 1 DAY), '10:30:00', 220.00, 'on-time'),
    ('QW102', 'Quillstone Air', 'QUILL-3', 'JFK', 'BOS',
     DATE_ADD(CURDATE(), INTERVAL 2 DAY), '15:00:00',
     DATE_ADD(CURDATE(), INTERVAL 2 DAY), '16:30:00', 220.00, 'delayed'),
    ('QW103', 'Quillstone Air', 'QUILL-2', 'BOS', 'JFK',
     DATE_ADD(CURDATE(), INTERVAL 7 DAY), '08:00:00',
     DATE_ADD(CURDATE(), INTERVAL 7 DAY), '09:30:00', 250.00, 'on-time'),
    ('QW104', 'Quillstone Air', 'QUILL-3', 'JFK', 'BOS',
     DATE_SUB(CURDATE(), INTERVAL 4 DAY), '11:00:00',
     DATE_SUB(CURDATE(), INTERVAL 4 DAY), '12:30:00', 180.00, 'delayed');

INSERT IGNORE INTO Ticket (
    ticket_id, email, airline_name, flight_number, card_type, card_num,
    card_name, expiration_date, purchase_date, purchase_time
) VALUES
    ('QW-TICKET-01', 'mira.vale@example.test', 'Quillstone Air', 'QW101',
     'credit', '0000000000000001', 'Mira Vale',
     DATE_ADD(CURDATE(), INTERVAL 2 YEAR), CURDATE(), CURTIME()),
    ('QW-TICKET-02', 'oren.finch@example.test', 'Quillstone Air', 'QW102',
     'debit', '0000000000000002', 'Oren Finch',
     DATE_ADD(CURDATE(), INTERVAL 2 YEAR), CURDATE(), CURTIME()),
    ('QW-TICKET-03', 'lena.moss@example.test', 'Quillstone Air', 'QW104',
     'credit', '0000000000000003', 'Lena Moss',
     DATE_ADD(CURDATE(), INTERVAL 2 YEAR), CURDATE(), CURTIME()),
    ('QW-TICKET-04', 'mira.vale@example.test', 'Quillstone Air', 'QW104',
     'debit', '0000000000000004', 'Mira Vale',
     DATE_ADD(CURDATE(), INTERVAL 2 YEAR), CURDATE(), CURTIME());

INSERT IGNORE INTO Reviews (email, flight_number, rating, comment)
VALUES (
    'mira.vale@example.test', 'QW104', 5,
    'Smooth ride under a bright morning sky.'
);
