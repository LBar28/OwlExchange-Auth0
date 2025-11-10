 SELECT * FROM OwlExchange.users;

drop database OwlExchange;
create database OwlExchange;

 CREATE USER 'flaskuser'@'localhost' IDENTIFIED BY 'NewStrongPassword123!';
GRANT ALL PRIVILEGES ON OwlExchange.* TO 'flaskuser'@'localhost';
FLUSH PRIVILEGES;

 -- Run App to create Model

use OwlExchange;
-- Admin
INSERT INTO users (firstname, lastname, username, email, password, role, is_active,require_password_change)
VALUES ('Admin', 'User', 'admin@admin.com', 'admin@admin.com', 'AdminAdmin1', 'Admin',1,0);

-- Sellers
INSERT INTO users (firstname, lastname, username, email, password, role, is_active,require_password_change)
VALUES 
('Olivia', 'Martin', 'olivia.martin@ksu.edu', 'olivia.martin@ksu.edu', 'Password1!', 'Seller',1,0),
('Liam', 'Walker', 'liam.walker@gmail.com', 'liam.walker@gmail.com', 'Password1!', 'Seller',1,0),
('Sophia', 'Patel', 'sophia.patel@ksu.edu', 'sophia.patel@ksu.edu', 'Password1!', 'Seller',1,0);

-- Buyers
INSERT INTO users (firstname, lastname, username, email, password, role, is_active,require_password_change)
VALUES
('James', 'Brown', 'james.brown@gmail.com', 'james.brown@gmail.com', 'Password1!', 'Buyer',1,0),
('Isabella', 'Lopez', 'isabella.lopez@ksu.edu', 'isabella.lopez@ksu.edu', 'Password1!', 'Buyer',1,0),
('Lucas', 'Davis', 'lucas.davis@yahoo.com', 'lucas.davis@yahoo.com', 'Password1!', 'Buyer',1,0);
