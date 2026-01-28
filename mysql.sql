-- CREATE TABLE IF NOT EXISTS users (
--     id INTEGER PRIMARY KEY AUTOINCREMENT,
--     email TEXT UNIQUE,
--     password TEXT,
--     role TEXT CHECK(role IN ('admin','student'))
-- );

-- INSERT INTO users (email, password, role)
-- VALUES ('prakash@gmail.com','1234', 'student');

-- SELECT * FROM users;


-- CREATE TABLE IF NOT EXISTS students (
--     id INTEGER PRIMARY KEY,
--     user_id INTEGER UNIQUE NOT NULL,
--     name TEXT NOT NULL,
--     register_no TEXT UNIQUE NOT NULL,
--     department TEXT NOT NULL,
--     year INTEGER NOT NULL,
--     room_no TEXT NOT NULL,

   

--     FOREIGN KEY (user_id) REFERENCES users(id)
-- );

-- INSERT INTO students
-- (id, user_id, name, register_no, department, year, room_no)
-- VALUES
-- (3, 3, 'Arun',    '2021CSE001',  'CSE',   3, 'B-204'),
-- (4, 4, 'Barath',  '2021ECE014',  'ECE',   3, 'A-101'),
-- (5, 5, 'Hari',    '2021MECH009', 'MECH',  3, 'C-305'),
-- (6, 6, 'Nagesh',  '2021CIVIL004','CIVIL', 3, 'A-102'),
-- (7, 7, 'Prakash', '2021CSE045',  'CSE',   3, 'B-204');



-- SELECT * FROM students;


-- CREATE TABLE rooms (
--     room_no TEXT PRIMARY KEY
-- );

-- INSERT INTO rooms (room_no) VALUES
-- ('101'),
-- ('102'),
-- ('103'),
-- ('104'),
-- ('105'),
-- ('201'),
-- ('202'),
-- ('203'),
-- ('204'),
-- ('205');


-- SELECT * FROM rooms;

-- SELECT COUNT(*) AS total_rooms FROM rooms;


-- SELECT COUNT(DISTINCT room_no) AS occupied_rooms
-- FROM students
-- WHERE room_no IS NOT NULL;



-- SELECT room_no
-- FROM students
-- GROUP BY room_no
-- HAVING COUNT(*) = 2;



-- SELECT r.room_no
-- FROM rooms r
-- LEFT JOIN students s ON r.room_no = s.room_no
-- GROUP BY r.room_no
-- HAVING COUNT(s.id) = 0;


-- SELECT r.room_no
-- FROM rooms r
-- LEFT JOIN students s ON r.room_no = s.room_no
-- GROUP BY r.room_no
-- HAVING COUNT(s.id) < 2;
  



-- CREATE TABLE IF NOT EXISTS mess_menu (
--     id INTEGER PRIMARY KEY AUTOINCREMENT,
--     day TEXT NOT NULL,
--     breakfast TEXT NOT NULL,
--     lunch TEXT NOT NULL,
--     snacks TEXT NOT NULL,
--     dinner TEXT NOT NULL
-- );

-- SELECT * FROM mess_menu


-- CREATE TABLE fees (
--     id INTEGER PRIMARY KEY AUTOINCREMENT,

--     student_id INTEGER NOT NULL,

--     total_amount INTEGER NOT NULL,
--     paid_amount INTEGER NOT NULL DEFAULT 0,

--     status TEXT NOT NULL CHECK (
--         status IN ('PAID', 'PARTIAL', 'PENDING')
--     ),

--     last_paid_date TEXT,
--     due_last_date TEXT,

--     FOREIGN KEY (student_id)
--         REFERENCES students(id)
--         ON DELETE CASCADE
-- );

-- INSERT INTO fees (student_id, total_amount, paid_amount, status)
-- SELECT
--     s.id,
--     50000,
--     0,
--     'PENDING'
-- FROM students s
-- WHERE s.id NOT IN (
--     SELECT student_id FROM fees
-- );

-- CREATE TABLE attendance (
--     id INTEGER PRIMARY KEY AUTOINCREMENT,

--     student_id INTEGER NOT NULL,
--     date TEXT NOT NULL,                 -- YYYY-MM-DD
--     status TEXT NOT NULL CHECK (
--         status IN ('PRESENT', 'ABSENT')
--     ),

--     UNIQUE(student_id, date),

--     FOREIGN KEY (student_id)
--         REFERENCES students(id)
--         ON DELETE CASCADE
-- );

-- CREATE TABLE complaints (
--     id INTEGER PRIMARY KEY AUTOINCREMENT,
--     student_id INTEGER NOT NULL,
--     complaint_text TEXT NOT NULL,

--     status TEXT NOT NULL
--         CHECK (status IN ('PENDING', 'PROCESS', 'RESOLVED'))
--         DEFAULT 'PENDING',

--     created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,

--     FOREIGN KEY (student_id) REFERENCES students(id)
-- );




-- CREATE TABLE student_messages (
--     id INTEGER PRIMARY KEY AUTOINCREMENT,

--     student_id INTEGER NOT NULL,

--     sender TEXT NOT NULL
--         CHECK (sender IN ('student', 'admin')),

--     message TEXT NOT NULL,

--     created_at TEXT NOT NULL
--         DEFAULT CURRENT_TIMESTAMP,

--     FOREIGN KEY (student_id) REFERENCES students(id)
-- );

-- CREATE TABLE announcements (
--     id INTEGER PRIMARY KEY AUTOINCREMENT,
--     title TEXT NOT NULL,
--     message TEXT NOT NULL,
--     created_at TEXT DEFAULT CURRENT_TIMESTAMP
-- );

-- CREATE TABLE announcement_likes (
--     id INTEGER PRIMARY KEY AUTOINCREMENT,
--     announcement_id INTEGER NOT NULL,
--     student_id INTEGER NOT NULL,
--     created_at TEXT DEFAULT CURRENT_TIMESTAMP,

--     UNIQUE (announcement_id, student_id),

--     FOREIGN KEY (announcement_id) REFERENCES announcements(id) ON DELETE CASCADE,
--     FOREIGN KEY (student_id) REFERENCES students(id) ON DELETE CASCADE
-- );