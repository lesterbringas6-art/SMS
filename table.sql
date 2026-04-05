-- Create database
CREATE DATABASE IF NOT EXISTS student_system;
USE student_system;

-- Users table
CREATE TABLE IF NOT EXISTS users (
    id INT AUTO_INCREMENT PRIMARY KEY,
    username VARCHAR(50) NOT NULL UNIQUE,
    password VARCHAR(255) NOT NULL,
    email VARCHAR(100) NOT NULL UNIQUE,
    role ENUM('student', 'professor', 'admin') NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Students table
CREATE TABLE IF NOT EXISTS students (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    name VARCHAR(100) NOT NULL,
    email VARCHAR(100) NOT NULL,
    phone VARCHAR(20),
    address TEXT,
    date_of_birth DATE,
    enrollment_date DATE DEFAULT CURRENT_DATE,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);

-- Professors table
CREATE TABLE IF NOT EXISTS professors (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    name VARCHAR(100) NOT NULL,
    email VARCHAR(100) NOT NULL,
    phone VARCHAR(20),
    department VARCHAR(100),
    qualification VARCHAR(100),
    joining_date DATE DEFAULT CURRENT_DATE,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);

-- Subjects table
CREATE TABLE IF NOT EXISTS subjects (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    code VARCHAR(20) NOT NULL UNIQUE,
    description TEXT,
    credits INT NOT NULL,
    professor_id INT,
    FOREIGN KEY (professor_id) REFERENCES professors(id) ON DELETE SET NULL
);

-- Enrollments table
CREATE TABLE IF NOT EXISTS enrollments (
    id INT AUTO_INCREMENT PRIMARY KEY,
    student_id INT NOT NULL,
    subject_id INT NOT NULL,
    enrollment_date DATE DEFAULT CURRENT_DATE,
    grade VARCHAR(2),
    FOREIGN KEY (student_id) REFERENCES students(id) ON DELETE CASCADE,
    FOREIGN KEY (subject_id) REFERENCES subjects(id) ON DELETE CASCADE,
    UNIQUE KEY (student_id, subject_id)
);

-- Insert admin user
INSERT INTO users (username, password, email, role) 
VALUES ('admin', '$2b$12$1xxxxxxxxxxxxxxxxxxxxuZLbwlOLrgMc5xLg48nM4T9xNy3vW', 'admin@school.com', 'admin');

-- Insert sample professors
INSERT INTO users (username, password, email, role)
VALUES 
('professor1', '$2b$12$1xxxxxxxxxxxxxxxxxxxxuZLbwlOLrgMc5xLg48nM4T9xNy3vW', 'prof1@school.com', 'professor'),
('professor2', '$2b$12$1xxxxxxxxxxxxxxxxxxxxuZLbwlOLrgMc5xLg48nM4T9xNy3vW', 'prof2@school.com', 'professor');

INSERT INTO professors (user_id, name, email, department, qualification)
VALUES 
(2, 'Dr. John Smith', 'prof1@school.com', 'Computer Science', 'PhD in Computer Science'),
(3, 'Dr. Jane Doe', 'prof2@school.com', 'Mathematics', 'PhD in Mathematics');

-- Insert sample subjects
INSERT INTO subjects (name, code, description, credits, professor_id)
VALUES 
('Introduction to Programming', 'CS101', 'Basic programming concepts using Python', 3, 1),
('Data Structures', 'CS201', 'Advanced data structures and algorithms', 4, 1),
('Calculus I', 'MATH101', 'Introduction to differential and integral calculus', 3, 2),
('Linear Algebra', 'MATH201', 'Vectors, matrices and linear transformations', 3, 2);

-- Insert sample students
INSERT INTO users (username, password, email, role)
VALUES 
('student1', '$2b$12$1xxxxxxxxxxxxxxxxxxxxuZLbwlOLrgMc5xLg48nM4T9xNy3vW', 'student1@school.com', 'student'),
('student2', '$2b$12$1xxxxxxxxxxxxxxxxxxxxuZLbwlOLrgMc5xLg48nM4T9xNy3vW', 'student2@school.com', 'student');

INSERT INTO students (user_id, name, email)
VALUES 
(4, 'Alice Johnson', 'student1@school.com'),
(5, 'Bob Williams', 'student2@school.com');

-- Enroll students in subjects
INSERT INTO enrollments (student_id, subject_id)
VALUES 
(1, 1), (1, 3),
