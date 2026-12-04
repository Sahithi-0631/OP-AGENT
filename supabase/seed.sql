-- Seed Data: Kurnool (20 Major Hospitals), Hyderabad, and Bengaluru
truncate public.notifications, public.op_bookings, public.doctors, public.hospitals restart identity cascade;

insert into public.hospitals (id, name, branch_name, city, state, address, phone, is_partner_network) values
-- Kurnool (Default Local City — 20 Major Hospitals)
('11111111-1111-1111-1111-111111111101', 'KIMS Hospital', 'Joharapuram Road', 'Kurnool', 'Andhra Pradesh', 'Survey No 42, Joharapuram Rd, Kurnool 518002', '+91-8518-277700', true),
('11111111-1111-1111-1111-111111111102', 'OMNI Hospitals', 'Kothapeta', 'Kurnool', 'Andhra Pradesh', '46/679, Kothapeta Main Rd, Kurnool 518001', '+91-8518-229900', true),
('11111111-1111-1111-1111-111111111103', 'Medicover Hospitals', 'Edururu', 'Kurnool', 'Andhra Pradesh', 'NH-44, Edururu, Kurnool 518003', '+91-8518-681000', true),
('11111111-1111-1111-1111-111111111104', 'Gowri Gopal Hospital', 'Budhawarapeta', 'Kurnool', 'Andhra Pradesh', 'Budhawarapeta Main Rd, Kurnool 518002', '+91-8518-221400', true),
('11111111-1111-1111-1111-111111111105', 'Aakash Hospitals', 'Gayatri Estates', 'Kurnool', 'Andhra Pradesh', 'Plot 18, Gayatri Estates, Kurnool 518002', '+91-8518-255100', true),
('11111111-1111-1111-1111-111111111106', 'Amrutha Heart Hospital', 'Gayatri Estates', 'Kurnool', 'Andhra Pradesh', 'Gayatri Estates Rd, Kurnool 518002', '+91-8518-259000', true),
('11111111-1111-1111-1111-111111111107', 'Agraseni Super Speciality Hospital', 'A-Camp', 'Kurnool', 'Andhra Pradesh', 'A-Camp Main Rd, Kurnool 518002', '+91-8518-246800', true),
('11111111-1111-1111-1111-111111111108', 'Kurnool Rainbow Hospitals', 'Joharapuram', 'Kurnool', 'Andhra Pradesh', 'Joharapuram Rd, Kurnool 518002', '+91-8518-274400', true),
('11111111-1111-1111-1111-111111111109', 'Ankura Apex Hospital', 'Gayatri Estates', 'Kurnool', 'Andhra Pradesh', 'Near Gayatri Estates Circle, Kurnool 518002', '+91-8518-238800', true),
('11111111-1111-1111-1111-111111111110', 'Sree Ashwini Hospitals', 'Nandyal Road', 'Kurnool', 'Andhra Pradesh', 'Nandyal Rd, Kurnool 518002', '+91-8518-227100', true),
('11111111-1111-1111-1111-111111111111', 'Thungabhadra Hospital', 'Ballari Chowrasta', 'Kurnool', 'Andhra Pradesh', 'Ballari Chowrasta, Kurnool 518001', '+91-8518-226300', true),
('11111111-1111-1111-1111-111111111112', 'Sri Sahasra Hospital', 'Park Road', 'Kurnool', 'Andhra Pradesh', 'Park Rd, Kurnool 518001', '+91-8518-231900', true),
('11111111-1111-1111-1111-111111111113', 'Aarka Hospital', 'C-Camp', 'Kurnool', 'Andhra Pradesh', 'C-Camp Center, Kurnool 518002', '+91-8518-241200', true),
('11111111-1111-1111-1111-111111111114', 'Maya''s Multispeciality Hospital', 'Venkataramana Colony', 'Kurnool', 'Andhra Pradesh', 'Venkataramana Colony, Kurnool 518003', '+91-8518-252600', true),
('11111111-1111-1111-1111-111111111115', 'Yashoda Specialty Clinic', 'Aditya Nagar', 'Kurnool', 'Andhra Pradesh', 'Aditya Nagar Main Rd, Kurnool 518003', '+91-8518-261500', true),
('11111111-1111-1111-1111-111111111116', 'Modern Eye Hospital', 'RS Road', 'Kurnool', 'Andhra Pradesh', 'Railway Station Rd, Kurnool 518001', '+91-8518-224400', true),
('11111111-1111-1111-1111-111111111117', 'Swami Super Speciality Netralayam', 'Bhagya Nagar', 'Kurnool', 'Andhra Pradesh', 'Bhagya Nagar, Kurnool 518004', '+91-8518-248900', true),
('11111111-1111-1111-1111-111111111118', 'Bone Eye & Trauma Care', 'Nandyal Checkpost', 'Kurnool', 'Andhra Pradesh', 'Nandyal Checkpost Rd, Kurnool 518003', '+91-8518-267700', true),
('11111111-1111-1111-1111-111111111119', 'R R Hospitals', 'Sunkesula Road', 'Kurnool', 'Andhra Pradesh', 'Sunkesula Rd, Kurnool 518004', '+91-8518-235500', true),
('11111111-1111-1111-1111-111111111120', 'GVR Children Hospital', 'Budhawarapeta', 'Kurnool', 'Andhra Pradesh', 'Near Old Bus Stand, Budhawarapeta, Kurnool 518002', '+91-8518-228100', true),

-- Hyderabad
('22222222-2222-2222-2222-222222222201', 'KIMS Hospitals', 'Secunderabad', 'Hyderabad', 'Telangana', '1-8-31/1, Minister Rd, Secunderabad, Hyderabad 500003', '+91-40-44885000', true),
('22222222-2222-2222-2222-222222222202', 'Apollo Hospitals', 'Jubilee Hills', 'Hyderabad', 'Telangana', 'Film Nagar, Jubilee Hills, Hyderabad 500033', '+91-40-23607777', true),
('22222222-2222-2222-2222-222222222203', 'Yashoda Hospitals', 'Somajiguda', 'Hyderabad', 'Telangana', 'Raj Bhavan Rd, Somajiguda, Hyderabad 500082', '+91-40-45674567', true),

-- Bengaluru
('33333333-3333-3333-3333-333333333301', 'Apollo Hospitals', 'Bannerghatta Road', 'Bengaluru', 'Karnataka', '154/11, Bannerghatta Rd, Bengaluru 560076', '+91-80-26304050', true),
('33333333-3333-3333-3333-333333333302', 'Manipal Hospital', 'Old Airport Road', 'Bengaluru', 'Karnataka', '98, HAL Old Airport Rd, Bengaluru 560017', '+91-80-25024444', true),
('33333333-3333-3333-3333-333333333303', 'Narayana Health City', 'Bommasandra', 'Bengaluru', 'Karnataka', '258/A, Hosur Rd, Bommasandra, Bengaluru 560099', '+91-80-71222222', true);

insert into public.doctors (
    id, hospital_id, full_name, specialty, qualification, consultation_fee_inr,
    avg_consult_minutes, is_available_today, doctor_arrived, op_start_time,
    current_serving_token, last_issued_token
) values
-- Kurnool Doctors
('aaaa1111-1111-1111-1111-111111111101', '11111111-1111-1111-1111-111111111101', 'Dr. Raghavendra Reddy', 'Cardiology', 'MD, DM (Cardiology)', 700, 12, true, false, '10:00 AM', 0, 2),
('aaaa1111-1111-1111-1111-111111111102', '11111111-1111-1111-1111-111111111101', 'Dr. Swapna Kumari', 'Gynecology', 'MS (OBG)', 500, 10, true, true, '09:30 AM', 4, 5),
('aaaa1111-1111-1111-1111-111111111103', '11111111-1111-1111-1111-111111111102', 'Dr. Venkata Rao', 'Orthopedics', 'MS (Ortho)', 600, 10, true, true, '09:00 AM', 7, 10),
('aaaa1111-1111-1111-1111-111111111104', '11111111-1111-1111-1111-111111111103', 'Dr. Farhana Begum', 'General Medicine', 'MD (General Medicine)', 450, 8, true, false, '10:30 AM', 0, 1),
('aaaa1111-1111-1111-1111-111111111105', '11111111-1111-1111-1111-111111111103', 'Dr. Sreenivasulu G', 'Pediatrics', 'MD (Pediatrics)', 450, 8, false, false, '11:00 AM', 0, 0),
('aaaa1111-1111-1111-1111-111111111106', '11111111-1111-1111-1111-111111111104', 'Dr. Padmavathi Devi', 'Gynecology', 'MD, DGO (OBG)', 500, 10, true, true, '09:30 AM', 3, 6),
('aaaa1111-1111-1111-1111-111111111107', '11111111-1111-1111-1111-111111111105', 'Dr. Harishankar Reddy', 'Orthopedics', 'MS (Ortho), MCh', 550, 12, true, false, '10:00 AM', 0, 3),
('aaaa1111-1111-1111-1111-111111111108', '11111111-1111-1111-1111-111111111106', 'Dr. Bhaskar Naidu', 'Cardiology', 'MD, DM (Cardiology)', 650, 12, true, true, '09:30 AM', 2, 4),
('aaaa1111-1111-1111-1111-111111111109', '11111111-1111-1111-1111-111111111107', 'Dr. Nagarjuna Gupta', 'Gastroenterology', 'MD, DM (Gastroenterology)', 650, 12, true, false, '10:30 AM', 0, 2),
('aaaa1111-1111-1111-1111-111111111110', '11111111-1111-1111-1111-111111111108', 'Dr. Sireesha Varma', 'Pediatrics', 'MD (Pediatrics), Fellowship Neonatology', 500, 10, true, true, '09:30 AM', 5, 7),
('aaaa1111-1111-1111-1111-111111111111', '11111111-1111-1111-1111-111111111109', 'Dr. Kavitha Prasad', 'Gynecology', 'MS (OBG)', 550, 10, true, false, '10:00 AM', 0, 1),
('aaaa1111-1111-1111-1111-111111111112', '11111111-1111-1111-1111-111111111110', 'Dr. Murali Mohan', 'General Medicine', 'MD (Internal Medicine)', 400, 8, true, true, '09:00 AM', 6, 9),
('aaaa1111-1111-1111-1111-111111111113', '11111111-1111-1111-1111-111111111111', 'Dr. Sudhakar Reddy', 'Orthopedics', 'MS (Ortho)', 500, 10, true, false, '10:30 AM', 0, 3),
('aaaa1111-1111-1111-1111-111111111114', '11111111-1111-1111-1111-111111111112', 'Dr. Anitha Kumari', 'ENT', 'MS (ENT)', 450, 10, true, true, '09:30 AM', 3, 5),
('aaaa1111-1111-1111-1111-111111111115', '11111111-1111-1111-1111-111111111113', 'Dr. Naveen Kumar', 'Dermatology', 'MD (DVL)', 450, 10, true, false, '10:00 AM', 0, 2),
('aaaa1111-1111-1111-1111-111111111116', '11111111-1111-1111-1111-111111111114', 'Dr. Maya Devi', 'Pulmonology', 'MD (Pulmonary Medicine)', 550, 12, true, true, '09:30 AM', 4, 6),
('aaaa1111-1111-1111-1111-111111111117', '11111111-1111-1111-1111-111111111115', 'Dr. Rajasekhar Goud', 'Endocrinology', 'MD, DM (Endocrinology)', 600, 12, true, false, '10:30 AM', 0, 2),
('aaaa1111-1111-1111-1111-111111111118', '11111111-1111-1111-1111-111111111116', 'Dr. Prasad Rao', 'Ophthalmology', 'MS (Ophthalmology)', 400, 10, true, true, '09:00 AM', 5, 8),
('aaaa1111-1111-1111-1111-111111111119', '11111111-1111-1111-1111-111111111117', 'Dr. Swaminathan V', 'Ophthalmology', 'MS, FICO (Retina)', 450, 10, true, false, '10:00 AM', 0, 3),
('aaaa1111-1111-1111-1111-111111111120', '11111111-1111-1111-1111-111111111118', 'Dr. Sai Charan', 'Orthopedics', 'MS (Ortho & Trauma)', 500, 10, true, true, '09:30 AM', 2, 4),
('aaaa1111-1111-1111-1111-111111111121', '11111111-1111-1111-1111-111111111119', 'Dr. Ramesh Chandra', 'Nephrology', 'MD, DM (Nephrology)', 650, 15, true, false, '10:30 AM', 0, 1),
('aaaa1111-1111-1111-1111-111111111122', '11111111-1111-1111-1111-111111111120', 'Dr. G V Ramana', 'Pediatrics', 'MD (Pediatrics)', 400, 8, true, true, '09:00 AM', 6, 9),

-- Hyderabad Doctors
('bbbb2222-2222-2222-2222-222222222201', '22222222-2222-2222-2222-222222222201', 'Dr. Madhukar Kulkarni', 'Neurology', 'MD, DM (Neurology)', 1100, 15, true, false, '10:30 AM', 0, 4),
('bbbb2222-2222-2222-2222-222222222202', '22222222-2222-2222-2222-222222222202', 'Dr. Ananya Deshmukh', 'Cardiology', 'MD, DM (Cardiology)', 1200, 12, true, true, '09:30 AM', 5, 8),
('bbbb2222-2222-2222-2222-222222222203', '22222222-2222-2222-2222-222222222203', 'Dr. Praveen Chander', 'Gastroenterology', 'MD, DM (Gastro)', 1000, 12, true, false, '11:00 AM', 0, 3),

-- Bengaluru Doctors
('cccc3333-3333-3333-3333-333333333301', '33333333-3333-3333-3333-333333333301', 'Dr. Vikramaditya Hegde', 'Cardiology', 'MD, DM (Cardiology)', 1300, 15, true, false, '10:00 AM', 0, 6),
('cccc3333-3333-3333-3333-333333333302', '33333333-3333-3333-3333-333333333302', 'Dr. Meera Nair', 'Dermatology', 'MD (DVL)', 900, 10, true, true, '09:30 AM', 3, 5),
('cccc3333-3333-3333-3333-333333333303', '33333333-3333-3333-3333-333333333303', 'Dr. Karthik Subramanian', 'Oncology', 'MD, DM (Medical Oncology)', 1400, 20, true, false, '10:30 AM', 0, 2);
