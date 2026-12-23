
-- 1. SAMPLE USERS
INSERT INTO users (name, email, password_hash, education)
VALUES
('Arun', 'arun@example.com', 'demo_hash_1', 'BCA'),
('Priya', 'priya@example.com', 'demo_hash_2', 'BSc');

-- 2. SAMPLE SKILLS
INSERT INTO skills (skill_name, category)
VALUES
('Python', 'Programming'),
('Web Development', 'Technical'),
('Data Science', 'Technical');

-- 3. USER SKILLS
INSERT INTO user_skills (user_id, skill_id, proficiency_level)
VALUES
(1, 1, 'Advanced'),
(1, 2, 'Intermediate'),
(2, 3, 'Beginner');

-- 4. SAMPLE COURSES
INSERT INTO courses
(course_name, description, duration, skill_id)
VALUES
('Python Basics', 'Learn Python programming', '30 Days', 1),
('Web Development', 'Learn HTML CSS and JavaScript', '45 Days', 2),
('Data Science', 'Introduction to Data Science', '60 Days', 3);

-- 5. ENROLLMENTS
INSERT INTO enrollments (user_id, course_id, progress)
VALUES
(1, 1, 40),
(2, 3, 20);

-- 6. SAMPLE JOBS
INSERT INTO jobs
(job_title, company_name, required_skills, location, job_type)
VALUES
('Python Developer', 'ABC Technologies',
 '["Python", "Flask"]', 'Chennai', 'Internship'),
('Web Developer', 'XYZ Solutions',
 '["HTML", "CSS", "JavaScript"]', 'Chennai', 'Full-time');

-- 7. APPLICATIONS
INSERT INTO applications (user_id, job_id)
VALUES
(1, 1),
(2, 2);

-- 8. RECOMMENDATIONS
INSERT INTO recommendations
(user_id, skill_id, course_id, recommendation_score)
VALUES
(1, 1, 1, 0.95),
(2, 3, 3, 0.90);
