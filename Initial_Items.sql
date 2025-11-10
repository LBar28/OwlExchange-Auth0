USE OwlExchange;

ALTER TABLE items 
MODIFY COLUMN status 
ENUM('Pending','Active','Removed','Sold','Exchanged','Donated','Rejected') 
DEFAULT 'Active';

-- ======================================
-- Olivia Martin’s Listings (Tech & School)
-- ======================================
INSERT INTO items (owner_id, name, description, category, item_condition, listing_type, price, status, image_filename)
VALUES
(2, 'MacBook Air 13” (2020)', 'Lightweight Apple laptop with excellent battery life — ideal for coursework or note-taking.', 'Electronics', 'Lightly Used', 'Sale', 650.00, 'Active', 'MacBook.jpeg'),
(2, 'Canon Home Printer', 'Compact Canon printer with USB cable and new black ink cartridge included.', 'Electronics', 'Lightly Used', 'Donation', 0.00, 'Active', 'Printer.jpeg'),
(2, 'HP DeskJet Printer', 'Reliable HP printer that prints fast and quietly. Great for dorm or apartment use.', 'Electronics', 'Lightly Used', 'Exchange', 0.00, 'Active', 'Printer2.jpeg'),
(2, 'Information Systems Textbook', 'Used textbook for Information Systems — lightly highlighted, clean pages.', 'Books', 'Lightly Used', 'Sale', 40.00, 'Active', 'InformationSystemsTextbook.jpeg'),
(2, 'Trigonometry Textbook', 'KSU math textbook in good condition — perfect for MATH 1113.', 'Books', 'Lightly Used', 'Sale', 35.00, 'Active', 'TrigonometryTextbook.jpeg'),
(2, 'TI-84 Plus Calculator', 'Fully functional graphing calculator with protective cover included.', 'Electronics', 'Lightly Used', 'Sale', 55.00, 'Active', 'Calculator.jpeg');

-- ======================================
-- Liam Walker’s Listings (Furniture & Decor)
-- ======================================
INSERT INTO items (owner_id, name, description, category, item_condition, listing_type, price, status, image_filename)
VALUES
(3, 'Folding Table', 'Durable white folding table — perfect for study sessions or dorm use.', 'Furniture', 'Lightly Used', 'Sale', 25.00, 'Active', 'CostcoTable.jpeg'),
(3, 'Folding Table Set', 'Set of multiple folding tables, great for group projects or campus events.', 'Furniture', 'Lightly Used', 'Donation', 0.00, 'Active', 'CostcoTable_1.jpeg'),
(3, 'Dorm Mini Fridge', 'Compact refrigerator ideal for dorms or small apartments — excellent working condition.', 'Appliances', 'Lightly Used', 'Sale', 90.00, 'Active', 'Fridge.jpeg'),
(3, 'KSU Desk Lamp', 'Black and gold adjustable desk lamp — perfect for late-night study sessions.', 'Home Decor', 'Lightly Used', 'Exchange', 0.00, 'Active', 'KSU_lamp.jpeg');

-- ======================================
-- Sophia Patel’s Listings (KSU Merch & Accessories)
-- ======================================
INSERT INTO items (owner_id, name, description, category, item_condition, listing_type, price, status, image_filename)
VALUES
(4, 'KSU Hoodie', 'Official Kennesaw State University hoodie — warm and cozy.', 'Clothing', 'Lightly Used', 'Sale', 20.00, 'Active', 'KSU_Hoodie.jpeg'),
(4, 'Gray KSU Hoodie', 'Soft gray hoodie featuring the official KSU logo — very comfortable fabric.', 'Clothing', 'Lightly Used', 'Sale', 22.00, 'Active', 'KSU_Hoodie2.jpeg'),
(4, 'KSU T-Shirt', 'Black and gold short-sleeve shirt with KSU logo print — brand new.', 'Clothing', 'Brand New', 'Sale', 15.00, 'Active', 'KSUShirt.jpeg'),
(4, 'KSU Hat', 'Adjustable black cap with embroidered owl logo — great school merch.', 'Accessories', 'Brand New', 'Sale', 12.00, 'Active', 'KSU_Hat.jpeg'),
(4, 'Limited Edition KSU Hat', 'Gray and gold limited-edition cap featuring the KSU emblem.', 'Accessories', 'Brand New', 'Sale', 14.00, 'Active', 'KSU_Hat2.jpeg'),
(4, 'Owl Plush Toy', 'Adorable plush owl — perfect dorm companion or gift for KSU students.', 'Toys', 'Brand New', 'Donation', 0.00, 'Active', 'Owl_Toy.jpeg'),
(4, 'KSU Binder', 'Durable three-ring binder in KSU colors — lightly used, great for class notes.', 'School Supplies', 'Lightly Used', 'Exchange', 0.00, 'Active', 'Binder.jpeg'),
(4, 'Student Laptop', 'Older laptop — works fine for note-taking and web browsing.', 'Electronics', 'Heavily Used', 'Donation', 0.00, 'Active', 'Laptop.jpeg');
