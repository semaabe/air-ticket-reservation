CREATE DATABASE IF NOT EXISTS air_ticket;
USE air_ticket;

CREATE TABLE Airline (
    airline_name VARCHAR(50) NOT NULL,
    PRIMARY KEY (airline_name)
);

CREATE TABLE Airport (
    name VARCHAR(10) NOT NULL,
    city VARCHAR(50) NOT NULL,
    country VARCHAR(50) NOT NULL,
    type VARCHAR(15) NOT NULL,
    PRIMARY KEY (name),
    CHECK (type IN ('domestic', 'international', 'both'))
);

CREATE TABLE Airplane (
    ap_id VARCHAR(20) NOT NULL,
    airline_name VARCHAR(50) NOT NULL,
    seat_num INT NOT NULL,
    manufacturer VARCHAR(50),
    age INT,
    PRIMARY KEY (ap_id),
    FOREIGN KEY (airline_name) REFERENCES Airline(airline_name),
    CHECK (seat_num > 0),
    CHECK (age >= 0)
);

CREATE TABLE Airline_Staff (
    as_username VARCHAR(50) NOT NULL,
    airline_name VARCHAR(50) NOT NULL,
    email VARCHAR(100) NOT NULL,
    password VARCHAR(255) NOT NULL,
    f_name VARCHAR(50) NOT NULL,
    l_name VARCHAR(50) NOT NULL,
    date_of_birth DATE NOT NULL,
    PRIMARY KEY (as_username),
    FOREIGN KEY (airline_name) REFERENCES Airline(airline_name)
);

CREATE TABLE Staff_Phone (
    as_username VARCHAR(50) NOT NULL,
    phone_number VARCHAR(20) NOT NULL,
    PRIMARY KEY (as_username, phone_number),
    FOREIGN KEY (as_username) REFERENCES Airline_Staff(as_username)
);

CREATE TABLE Flight (
    flight_number VARCHAR(10) NOT NULL,
    airline_name VARCHAR(50) NOT NULL,
    ap_id VARCHAR(20) NOT NULL,
    departure_airport VARCHAR(10) NOT NULL,
    arrival_airport VARCHAR(10) NOT NULL,
    departure_date DATE NOT NULL,
    departure_time TIME NOT NULL,
    arrival_date DATE NOT NULL,
    arrival_time TIME NOT NULL,
    base_price DECIMAL(10,2) NOT NULL,
    status VARCHAR(10) NOT NULL DEFAULT 'on-time',
    PRIMARY KEY (flight_number),
    FOREIGN KEY (airline_name) REFERENCES Airline(airline_name),
    FOREIGN KEY (ap_id) REFERENCES Airplane(ap_id),
    FOREIGN KEY (departure_airport) REFERENCES Airport(name),
    FOREIGN KEY (arrival_airport) REFERENCES Airport(name)
);

CREATE TABLE Customer (
    email VARCHAR(100) NOT NULL,
    name VARCHAR(100) NOT NULL,
    password VARCHAR(255) NOT NULL,
    building_num VARCHAR(10),
    street VARCHAR(100),
    city VARCHAR(50),
    state VARCHAR(50),
    phone_num VARCHAR(20),
    passport_num VARCHAR(30),
    passport_expiration DATE,
    passport_country VARCHAR(50),
    date_of_birth DATE,
    PRIMARY KEY (email)
);

CREATE TABLE Ticket (
    ticket_id VARCHAR(20) NOT NULL,
    email VARCHAR(100) NOT NULL,
    airline_name VARCHAR(50) NOT NULL,
    flight_number VARCHAR(10) NOT NULL,
    card_type VARCHAR(10) NOT NULL,
    card_num VARCHAR(19) NOT NULL,
    card_name VARCHAR(100) NOT NULL,
    expiration_date DATE NOT NULL,
    purchase_date DATE NOT NULL,
    purchase_time TIME NOT NULL,
    PRIMARY KEY (ticket_id),
    FOREIGN KEY (email) REFERENCES Customer(email),
    FOREIGN KEY (airline_name) REFERENCES Airline(airline_name),
    FOREIGN KEY (flight_number) REFERENCES Flight(flight_number)
);

CREATE TABLE Reviews (
    email VARCHAR(100) NOT NULL,
    flight_number VARCHAR(10) NOT NULL,
    rating INT NOT NULL,
    comment VARCHAR(500),
    PRIMARY KEY (email, flight_number),
    FOREIGN KEY (email) REFERENCES Customer(email),
    FOREIGN KEY (flight_number) REFERENCES Flight(flight_number)
);
