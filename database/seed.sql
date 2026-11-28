-- ====================================================================
-- SmartLivestock Seed Data
-- Database: smartlivestock_db
-- Includes realistic demo data for:
-- 1 Admin, 3 Farmers, 2 Veterinarians
-- 3 Farms, 20 Livestock, 50+ Health Records, 20+ Feeding Records
-- 10+ Vaccination Records, 10+ Disease History Records, 10+ Treatments
-- AI predictions, Health alerts, and IoT Sensor readings
-- Passwords hash for all users: 'Password123!' -> $2b$12$EixZaYVK1fsbw1ZfbX3OXePaWxn96p36WQoeg6Lruj3vjPGga31lW
-- ====================================================================

USE smartlivestock_db;

SET FOREIGN_KEY_CHECKS = 0;

TRUNCATE TABLE sensor_readings;
TRUNCATE TABLE health_alerts;
TRUNCATE TABLE ai_predictions;
TRUNCATE TABLE treatments;
TRUNCATE TABLE medicines;
TRUNCATE TABLE vaccinations;
TRUNCATE TABLE vaccines;
TRUNCATE TABLE disease_history;
TRUNCATE TABLE diseases;
TRUNCATE TABLE feeding_records;
TRUNCATE TABLE health_records;
TRUNCATE TABLE veterinarians;
TRUNCATE TABLE livestock;
TRUNCATE TABLE farms;
TRUNCATE TABLE users;

SET FOREIGN_KEY_CHECKS = 1;

-- ====================================================================
-- 1. SEED USERS (1 Admin, 3 Farmers, 2 Vets)
-- ====================================================================
INSERT INTO users (user_id, full_name, email, password_hash, phone, role) VALUES
(1, 'System Administrator', 'admin@smartlivestock.com', '$2b$12$EixZaYVK1fsbw1ZfbX3OXePaWxn96p36WQoeg6Lruj3vjPGga31lW', '+19876543210', 'ADMIN'),
(2, 'Ramesh Kumar', 'ramesh@greenvalley.com', '$2b$12$EixZaYVK1fsbw1ZfbX3OXePaWxn96p36WQoeg6Lruj3vjPGga31lW', '+919876543210', 'FARMER'),
(3, 'Suresh Patel', 'suresh@sunshinedairy.com', '$2b$12$EixZaYVK1fsbw1ZfbX3OXePaWxn96p36WQoeg6Lruj3vjPGga31lW', '+919876543211', 'FARMER'),
(4, 'Anita Sharma', 'anita@highlandcattle.com', '$2b$12$EixZaYVK1fsbw1ZfbX3OXePaWxn96p36WQoeg6Lruj3vjPGga31lW', '+919876543212', 'FARMER'),
(5, 'Dr. Rajesh Verma', 'dr.verma@livestockvet.org', '$2b$12$EixZaYVK1fsbw1ZfbX3OXePaWxn96p36WQoeg6Lruj3vjPGga31lW', '+919876543213', 'VETERINARIAN'),
(6, 'Dr. Priya Nair', 'dr.nair@animalcare.org', '$2b$12$EixZaYVK1fsbw1ZfbX3OXePaWxn96p36WQoeg6Lruj3vjPGga31lW', '+919876543214', 'VETERINARIAN');

-- ====================================================================
-- 2. SEED VETERINARIANS
-- ====================================================================
INSERT INTO veterinarians (veterinarian_id, user_id, specialization, license_number, experience_years) VALUES
(1, 5, 'Bovine & Large Animal Surgery', 'VET-LIC-2018-8841', 8),
(2, 6, 'Livestock Epidemiology & Disease Control', 'VET-LIC-2020-9932', 5);

-- ====================================================================
-- 3. SEED FARMS (3 Farms)
-- ====================================================================
INSERT INTO farms (farm_id, farmer_id, farm_name, location, city, state, total_area) VALUES
(1, 2, 'Green Valley Dairy Farm', 'NH-48, Sector 12', 'Anand', 'Gujarat', 25.50),
(2, 3, 'Sunshine Meadows Farm', 'Village Plot 40, Rural Post', 'Karnal', 'Haryana', 40.00),
(3, 4, 'Highland Organic Livestock', 'Hilltop Road, Zone B', 'Pune', 'Maharashtra', 18.75);

-- ====================================================================
-- 4. SEED LIVESTOCK (20 Animals)
-- ====================================================================
INSERT INTO livestock (animal_id, farm_id, tag_number, species, breed, gender, date_of_birth, current_weight, status, acquisition_date) VALUES
(1, 1, 'COW-101', 'Cow', 'Holstein Friesian', 'Female', '2021-03-15', 520.00, 'Healthy', '2021-04-01'),
(2, 1, 'COW-102', 'Cow', 'Jersey', 'Female', '2020-11-10', 485.50, 'Under Observation', '2020-12-05'),
(3, 1, 'COW-103', 'Cow', 'Gir', 'Female', '2022-01-20', 430.00, 'Sick', '2022-02-15'),
(4, 1, 'COW-104', 'Cow', 'Sahiwal', 'Female', '2021-07-05', 460.00, 'Healthy', '2021-08-01'),
(5, 1, 'BUF-105', 'Buffalo', 'Murrah', 'Female', '2019-05-12', 610.00, 'Healthy', '2019-06-01'),
(6, 1, 'BUF-106', 'Buffalo', 'Jafarabadi', 'Female', '2020-08-25', 640.00, 'Recovered', '2020-09-10'),
(7, 2, 'COW-201', 'Cow', 'Holstein Friesian', 'Female', '2022-05-14', 510.00, 'Healthy', '2022-06-01'),
(8, 2, 'COW-202', 'Cow', 'Red Sindhi', 'Female', '2021-09-30', 445.00, 'Healthy', '2021-10-15'),
(9, 2, 'BUF-203', 'Buffalo', 'Nili-Ravi', 'Female', '2020-02-18', 590.00, 'Under Observation', '2020-03-01'),
(10, 2, 'BUF-204', 'Buffalo', 'Murrah', 'Female', '2021-12-01', 570.00, 'Healthy', '2022-01-10'),
(11, 2, 'GOT-205', 'Goat', 'Beetal', 'Male', '2023-01-10', 45.00, 'Healthy', '2023-02-01'),
(12, 2, 'GOT-206', 'Goat', 'Jamnapari', 'Female', '2023-03-22', 38.50, 'Healthy', '2023-04-05'),
(13, 3, 'COW-301', 'Cow', 'Jersey', 'Female', '2021-06-18', 475.00, 'Healthy', '2021-07-01'),
(14, 3, 'COW-302', 'Cow', 'Gir', 'Female', '2022-04-09', 420.00, 'Sick', '2022-05-01'),
(15, 3, 'SHP-303', 'Sheep', 'Marwari', 'Female', '2023-02-11', 32.00, 'Healthy', '2023-03-01'),
(16, 3, 'SHP-304', 'Sheep', 'Deccani', 'Male', '2023-04-15', 35.50, 'Healthy', '2023-05-10'),
(17, 3, 'GOT-305', 'Goat', 'Sirohi', 'Female', '2022-10-05', 41.00, 'Healthy', '2022-11-01'),
(18, 3, 'COW-306', 'Cow', 'Sahiwal', 'Female', '2020-09-12', 490.00, 'Healthy', '2020-10-01'),
(19, 1, 'COW-107', 'Cow', 'Holstein Friesian', 'Male', '2022-08-20', 550.00, 'Healthy', '2022-09-01'),
(20, 2, 'BUF-207', 'Buffalo', 'Bhadawari', 'Female', '2021-01-15', 580.00, 'Healthy', '2021-02-01');

-- ====================================================================
-- 5. SEED MASTER DATA (Diseases, Vaccines, Medicines)
-- ====================================================================
INSERT INTO diseases (disease_id, disease_name, description, common_symptoms, severity) VALUES
(1, 'Bovine Fever', 'Acute viral infection causing high body temperature and lethargy.', 'High temperature, loss of appetite, reduced milk yield', 'HIGH'),
(2, 'Foot and Mouth Disease (FMD)', 'Highly contagious viral disease affecting cloven-hoofed animals.', 'Blisters on feet/mouth, drooling, lameness', 'CRITICAL'),
(3, 'Mastitis', 'Inflammation of the mammary gland/udder, common in dairy cows.', 'Swollen udder, abnormal milk, fever', 'HIGH'),
(4, 'Bovine Respiratory Syncytial Virus (BRSV)', 'Respiratory infection causing breathing difficulty.', 'Coughing, nasal discharge, fever, labored breathing', 'MEDIUM'),
(5, 'Digestive Disorder / Rumen Acidosis', 'Digestive upset caused by sudden grain intake changes.', 'Bloating, diarrhea, reduced activity', 'MEDIUM'),
(6, 'Parasite Infection (Worms)', 'Internal parasite infestation leading to weight loss and anemia.', 'Weight loss, dull coat, diarrhea, anemia', 'LOW');

INSERT INTO vaccines (vaccine_id, vaccine_name, description, recommended_interval_days) VALUES
(1, 'FMD Vaccine (Raksha-OV)', 'Protection against Foot & Mouth Disease viruses', 180),
(2, 'HS & BQ Combined Vaccine', 'Hemorrhagic Septicemia & Black Quarter defense', 365),
(3, 'Brucellosis Strain 19', 'Preventive vaccine against bovine brucellosis', 365),
(4, 'PPR Vaccine (Goat & Sheep)', 'Peste des Petits Ruminants protection', 365),
(5, 'Anthrax Spore Vaccine', 'Protects against Bacillus anthracis', 365);

INSERT INTO medicines (medicine_id, medicine_name, medicine_type, description) VALUES
(1, 'Oxytetracycline Injection 10%', 'Antibiotic', 'Broad-spectrum antibiotic for bacterial infections and respiratory illness.'),
(2, 'Meloxicam Oral Suspension', 'Analgesic / Anti-inflammatory', 'Non-steroidal anti-inflammatory drug for pain relief and fever reduction.'),
(3, 'Ceptriaxone Sodium 3g', 'Antibiotic', 'Cephalosporin antibiotic for severe systemic and udder infections.'),
(4, 'Albendazole Oral Suspension', 'Dewormer / Anthelmintic', 'Broad-spectrum anthelmintic for stomach worms and fluke control.'),
(5, 'Multivitamin & Liver Extract', 'Supplement', 'Tonic for appetite stimulation and recovery speed.');

-- ====================================================================
-- 6. SEED HEALTH RECORDS (50+ records)
-- ====================================================================
INSERT INTO health_records (health_record_id, animal_id, recorded_at, body_temperature, heart_rate, activity_level, food_intake, water_intake, weight, symptoms, notes) VALUES
-- Animal 1 (Healthy)
(1, 1, '2026-08-01 08:00:00', 38.5, 65, 'NORMAL', 14.5, 45.0, 518.0, 'None', 'Normal morning checkup'),
(2, 1, '2026-08-04 08:00:00', 38.6, 68, 'NORMAL', 15.0, 46.0, 519.5, 'None', 'Good milk production'),
(3, 1, '2026-08-07 08:00:00', 38.4, 64, 'NORMAL', 15.2, 47.0, 520.0, 'None', 'Routine observation clear'),

-- Animal 2 (Under Observation)
(4, 2, '2026-08-01 08:30:00', 38.8, 70, 'NORMAL', 12.0, 40.0, 488.0, 'Mild coughing', 'Observed slight cough in morning'),
(5, 2, '2026-08-04 08:30:00', 39.4, 78, 'LOW', 9.5, 32.0, 486.0, 'Fever, reduced appetite', 'Temperature elevated above normal range'),
(6, 2, '2026-08-07 08:30:00', 39.2, 75, 'LOW', 10.0, 35.0, 485.5, 'Slight nasal discharge', 'Monitored by farm hand'),

-- Animal 3 (Sick - Fever/Mastitis)
(7, 3, '2026-08-02 09:00:00', 39.0, 72, 'NORMAL', 11.0, 38.0, 432.0, 'Udder tenderness', 'Early stage udder swelling noted'),
(8, 3, '2026-08-05 09:00:00', 40.2, 92, 'LOW', 6.0, 22.0, 431.0, 'High fever, hard swollen udder, lethargy', 'Critical vitals drop, severe discomfort'),
(9, 3, '2026-08-07 09:00:00', 40.1, 90, 'LOW', 6.5, 24.0, 430.0, 'Persistent fever, milk clots', 'Under active vet treatment regimen'),

-- Animal 4 (Healthy)
(10, 4, '2026-08-01 09:30:00', 38.6, 66, 'NORMAL', 13.5, 42.0, 458.0, 'None', 'Normal feed response'),
(11, 4, '2026-08-07 09:30:00', 38.5, 65, 'NORMAL', 14.0, 43.0, 460.0, 'None', 'Vitals within baseline'),

-- Animal 5 (Buffalo Healthy)
(12, 5, '2026-08-01 10:00:00', 38.1, 58, 'NORMAL', 18.0, 55.0, 608.0, 'None', 'Active grazing'),
(13, 5, '2026-08-07 10:00:00', 38.2, 60, 'HIGH', 18.5, 56.0, 610.0, 'None', 'Excellent condition'),

-- Animal 6 (Recovered)
(14, 6, '2026-07-20 10:30:00', 39.8, 85, 'LOW', 8.0, 28.0, 635.0, 'Diarrhea, weakness', 'Acidosis signs'),
(15, 6, '2026-08-01 10:30:00', 38.7, 68, 'NORMAL', 16.0, 50.0, 638.0, 'Mild weakness', 'Post-treatment recovery phase'),
(16, 6, '2026-08-07 10:30:00', 38.3, 62, 'NORMAL', 17.5, 52.0, 640.0, 'None', 'Fully recovered'),

-- Animal 7-12 (Farms 2)
(17, 7, '2026-08-02 08:00:00', 38.4, 64, 'NORMAL', 14.0, 44.0, 508.0, 'None', 'Normal'),
(18, 7, '2026-08-07 08:00:00', 38.5, 66, 'NORMAL', 14.2, 45.0, 510.0, 'None', 'Normal'),
(19, 8, '2026-08-03 08:30:00', 38.6, 67, 'NORMAL', 12.5, 40.0, 444.0, 'None', 'Normal'),
(20, 8, '2026-08-07 08:30:00', 38.6, 65, 'NORMAL', 13.0, 41.0, 445.0, 'None', 'Normal'),
(21, 9, '2026-08-03 09:00:00', 39.3, 80, 'LOW', 10.0, 32.0, 592.0, 'Sluggish movement', 'Under observation'),
(22, 9, '2026-08-07 09:00:00', 39.5, 82, 'LOW', 9.0, 30.0, 590.0, 'High temperature, reduced feed', 'Observed high temp'),
(23, 10, '2026-08-04 09:30:00', 38.2, 60, 'NORMAL', 17.0, 50.0, 568.0, 'None', 'Normal'),
(24, 10, '2026-08-07 09:30:00', 38.3, 61, 'NORMAL', 17.5, 52.0, 570.0, 'None', 'Normal'),
(25, 11, '2026-08-05 10:00:00', 39.0, 75, 'HIGH', 2.5, 6.0, 44.5, 'None', 'Goat active'),
(26, 11, '2026-08-07 10:00:00', 38.9, 74, 'NORMAL', 2.6, 6.2, 45.0, 'None', 'Normal'),
(27, 12, '2026-08-05 10:30:00', 38.8, 72, 'NORMAL', 2.2, 5.5, 38.0, 'None', 'Normal'),
(28, 12, '2026-08-07 10:30:00', 38.8, 73, 'NORMAL', 2.3, 5.6, 38.5, 'None', 'Normal'),

-- Animal 13-20 (Farm 3 & extras)
(29, 13, '2026-08-02 07:30:00', 38.5, 66, 'NORMAL', 13.0, 41.0, 474.0, 'None', 'Normal'),
(30, 13, '2026-08-07 07:30:00', 38.6, 65, 'NORMAL', 13.5, 42.0, 475.0, 'None', 'Normal'),
(31, 14, '2026-08-04 08:00:00', 39.9, 88, 'LOW', 7.5, 25.0, 422.0, 'High fever, heavy breathing', 'Sick condition'),
(32, 14, '2026-08-07 08:00:00', 40.0, 89, 'LOW', 7.0, 23.0, 420.0, 'Persistent respiratory distress', 'Under vet treatment'),
(33, 15, '2026-08-05 08:30:00', 39.1, 78, 'NORMAL', 1.8, 4.0, 31.8, 'None', 'Normal'),
(34, 15, '2026-08-07 08:30:00', 39.0, 76, 'NORMAL', 1.9, 4.2, 32.0, 'None', 'Normal'),
(35, 16, '2026-08-06 09:00:00', 39.0, 75, 'NORMAL', 2.0, 4.5, 35.2, 'None', 'Normal'),
(36, 16, '2026-08-07 09:00:00', 38.9, 74, 'NORMAL', 2.1, 4.6, 35.5, 'None', 'Normal'),
(37, 17, '2026-08-06 09:30:00', 38.8, 70, 'NORMAL', 2.4, 5.8, 40.8, 'None', 'Normal'),
(38, 17, '2026-08-07 09:30:00', 38.7, 71, 'NORMAL', 2.5, 6.0, 41.0, 'None', 'Normal'),
(39, 18, '2026-08-06 10:00:00', 38.4, 63, 'NORMAL', 14.0, 44.0, 488.0, 'None', 'Normal'),
(40, 18, '2026-08-07 10:00:00', 38.5, 64, 'NORMAL', 14.5, 45.0, 490.0, 'None', 'Normal'),
(41, 19, '2026-08-06 10:30:00', 38.3, 62, 'NORMAL', 16.0, 50.0, 548.0, 'None', 'Normal'),
(42, 19, '2026-08-07 10:30:00', 38.4, 63, 'NORMAL', 16.5, 51.0, 550.0, 'None', 'Normal'),
(43, 20, '2026-08-06 11:00:00', 38.2, 59, 'NORMAL', 17.0, 53.0, 578.0, 'None', 'Normal'),
(44, 20, '2026-08-07 11:00:00', 38.3, 60, 'NORMAL', 17.2, 54.0, 580.0, 'None', 'Normal');

-- Additional historical health records for trend rendering
INSERT INTO health_records (animal_id, recorded_at, body_temperature, heart_rate, activity_level, food_intake, water_intake, weight, symptoms, notes) VALUES
(1, '2026-07-15 08:00:00', 38.4, 64, 'NORMAL', 14.0, 44.0, 515.0, 'None', 'Baseline historical'),
(1, '2026-07-22 08:00:00', 38.5, 65, 'NORMAL', 14.2, 45.0, 516.5, 'None', 'Historical trend'),
(2, '2026-07-20 08:30:00', 38.6, 68, 'NORMAL', 12.5, 42.0, 490.0, 'None', 'Pre-symptom baseline'),
(3, '2026-07-25 09:00:00', 38.7, 69, 'NORMAL', 13.0, 41.0, 435.0, 'None', 'Pre-infection baseline'),
(14, '2026-07-20 08:00:00', 38.6, 66, 'NORMAL', 12.0, 40.0, 425.0, 'None', 'Baseline record');

-- ====================================================================
-- 7. SEED FEEDING RECORDS (20+ records)
-- ====================================================================
INSERT INTO feeding_records (animal_id, feeding_time, feed_type, quantity, water_quantity, notes) VALUES
(1, '2026-08-07 07:00:00', 'Green Fodder & Concentrates', 15.0, 45.0, 'Morning feeding complete'),
(2, '2026-08-07 07:15:00', 'Mixed Silage & Bran', 10.0, 35.0, 'Appetite reduced by 25%'),
(3, '2026-08-07 07:30:00', 'Medicated Soft Mash', 6.5, 24.0, 'Offered soft mash under vet instructions'),
(4, '2026-08-07 07:45:00', 'Green Clover & Hay', 14.0, 43.0, 'Standard feed ration'),
(5, '2026-08-07 08:00:00', 'Cottonseed Cake & Fodder', 18.5, 56.0, 'High energy diet for milking buffalo'),
(6, '2026-08-07 08:15:00', 'Alfalfa & Grain Mix', 17.5, 52.0, 'Post-recovery diet'),
(7, '2026-08-07 07:00:00', 'Silage Mix', 14.2, 45.0, 'Normal feed'),
(8, '2026-08-07 07:15:00', 'Dry Straw & Concentrates', 13.0, 41.0, 'Normal feed'),
(9, '2026-08-07 07:30:00', 'Green Fodder', 9.0, 30.0, 'Monitoring intake'),
(10, '2026-08-07 07:45:00', 'High Yield Mix', 17.5, 52.0, 'Normal feed'),
(11, '2026-08-07 08:00:00', 'Goat Grain Pellets & Leaves', 2.6, 6.2, 'Morning pellet feed'),
(12, '2026-08-07 08:15:00', 'Goat Grain Pellets & Leaves', 2.3, 5.6, 'Normal feed'),
(13, '2026-08-07 07:00:00', 'Highland Grass & Grain', 13.5, 42.0, 'Normal feed'),
(14, '2026-08-07 07:15:00', 'Medicated Mash', 7.0, 23.0, 'Sick feed allowance'),
(15, '2026-08-07 07:30:00', 'Sheep Mineral Fodder', 1.9, 4.2, 'Normal feed'),
(16, '2026-08-07 07:45:00', 'Sheep Mineral Fodder', 2.1, 4.6, 'Normal feed'),
(17, '2026-08-07 08:00:00', 'Goat Fodder', 2.5, 6.0, 'Normal feed'),
(18, '2026-08-07 08:15:00', 'Green Fodder', 14.5, 45.0, 'Normal feed'),
(19, '2026-08-07 08:30:00', 'Bull Grain Ration', 16.5, 51.0, 'High protein ration'),
(20, '2026-08-07 08:45:00', 'Silage', 17.2, 54.0, 'Normal feed');

-- ====================================================================
-- 8. SEED VACCINATIONS (10+ records including upcoming due dates)
-- ====================================================================
INSERT INTO vaccinations (vaccination_id, animal_id, vaccine_id, administered_by, vaccination_date, next_due_date, notes) VALUES
(1, 1, 1, 5, '2026-02-15', '2026-08-14', 'FMD bi-annual booster due in 7 days'),
(2, 2, 1, 5, '2026-02-15', '2026-08-14', 'FMD bi-annual booster due in 7 days'),
(3, 3, 3, 5, '2025-08-10', '2026-08-10', 'Brucellosis booster due in 3 days'),
(4, 4, 2, 5, '2025-09-01', '2026-09-01', 'HS & BQ annual shot scheduled'),
(5, 5, 1, 5, '2026-03-01', '2026-08-28', 'FMD booster due later this month'),
(6, 7, 1, 6, '2026-02-10', '2026-08-09', 'FMD booster due in 2 days'),
(7, 8, 2, 6, '2025-10-10', '2026-10-10', 'HS & BQ intact'),
(8, 11, 4, 6, '2025-08-12', '2026-08-12', 'PPR vaccine due in 5 days'),
(9, 12, 4, 6, '2025-08-12', '2026-08-12', 'PPR vaccine due in 5 days'),
(10, 15, 4, 6, '2025-08-15', '2026-08-15', 'PPR sheep booster due in 8 days'),
(11, 19, 5, 5, '2025-08-11', '2026-08-11', 'Anthrax spore vaccine due in 4 days');

-- ====================================================================
-- 9. SEED DISEASE HISTORY (10+ records)
-- ====================================================================
INSERT INTO disease_history (history_id, animal_id, disease_id, diagnosed_by, diagnosis_date, symptoms, diagnosis_notes, recovery_date, status) VALUES
(1, 3, 3, 5, '2026-08-05', 'High fever, hard swollen udder, milk clots', 'Diagnosed Acute Mastitis upon clinical physical exam.', NULL, 'Active'),
(2, 14, 4, 6, '2026-08-04', 'High fever, nasal discharge, heavy breathing', 'Respiratory syncytial infection confirmed.', NULL, 'Active'),
(3, 6, 5, 5, '2026-07-20', 'Severe bloating, loose stools, lethargy', 'Rumen acidosis caused by accidental excess grain intake.', '2026-07-30', 'Recovered'),
(4, 2, 1, 5, '2026-08-06', 'Elevated temperature (39.4C), mild cough', 'Early stage bovine fever under observation.', NULL, 'Active'),
(5, 9, 1, 6, '2026-08-06', 'Elevated temp (39.5C), weakness', 'Unspecified feverish state.', NULL, 'Active'),
(6, 1, 6, 5, '2025-11-10', 'Dull coat, weight stagnation', 'Routine fecal test showed worm infestation.', '2025-11-25', 'Recovered'),
(7, 5, 6, 5, '2025-10-05', 'Mild diarrhea', 'Internal parasites treated with Albendazole.', '2025-10-18', 'Recovered'),
(8, 8, 6, 6, '2026-01-15', 'Weight drop', 'Parasitic infection resolved successfully.', '2026-01-28', 'Recovered'),
(9, 18, 5, 6, '2025-12-01', 'Bloating', 'Mild indigestion, resolved with probiotic culture.', '2025-12-05', 'Recovered'),
(10, 10, 6, 6, '2026-03-10', 'Rough coat', 'Dewormed and cleared.', '2026-03-20', 'Recovered');

-- ====================================================================
-- 10. SEED TREATMENTS (10+ records)
-- ====================================================================
INSERT INTO treatments (treatment_id, animal_id, veterinarian_id, disease_id, treatment_date, treatment_description, medicine_id, dosage, duration, status, notes) VALUES
(1, 3, 1, 3, '2026-08-05', 'Intramammary and systemic antibiotic therapy with anti-inflammatory support', 3, '3g IV daily', '5 days', 'Ongoing', 'Cow isolated in quarantine stall'),
(2, 3, 1, 3, '2026-08-05', 'Anti-inflammatory fever reduction administration', 2, '30ml oral daily', '3 days', 'Ongoing', 'To reduce pain and body temperature'),
(3, 14, 2, 4, '2026-08-04', 'Broad-spectrum antibiotic course for respiratory tract infection', 1, '20ml IM daily', '5 days', 'Ongoing', 'Monitor breathing pattern every 6h'),
(4, 2, 1, 1, '2026-08-06', 'Fever management and supportive care', 2, '25ml oral daily', '3 days', 'Ongoing', 'Keep in shaded ventilated shed'),
(5, 9, 2, 1, '2026-08-06', 'Fever management and multivitamin support', 5, '15ml IM daily', '4 days', 'Ongoing', 'Appetite booster given'),
(6, 6, 1, 5, '2026-07-20', 'Rumen buffering therapy and hydration IV', 5, '500ml IV drip', '2 days', 'Completed', 'Normal digestion restored'),
(7, 1, 1, 6, '2025-11-10', 'Deworming treatment', 4, '100ml oral single dose', '1 day', 'Completed', 'Fecal re-test negative'),
(8, 5, 1, 6, '2025-10-05', 'Deworming therapy', 4, '120ml oral single dose', '1 day', 'Completed', 'Full recovery'),
(9, 8, 2, 6, '2026-01-15', 'Deworming therapy', 4, '90ml oral single dose', '1 day', 'Completed', 'Cleared'),
(10, 18, 2, 5, '2025-12-01', 'Oral digestive tonic', 5, '200ml oral', '3 days', 'Completed', 'Resolved');

-- ====================================================================
-- 11. SEED AI PREDICTIONS
-- DISCLAIMER: AI output is a risk estimate for monitoring purposes, not a veterinary diagnosis.
-- ====================================================================
INSERT INTO ai_predictions (prediction_id, animal_id, health_record_id, predicted_risk, risk_score, possible_condition, model_version, prediction_timestamp) VALUES
(1, 3, 8, 'HIGH', 92.50, 'High Risk of Acute Mastitis / Febrile Illness', 'v1.0', '2026-08-05 09:05:00'),
(2, 3, 9, 'HIGH', 94.10, 'High Risk of Severe Systemic Infection', 'v1.0', '2026-08-07 09:05:00'),
(3, 14, 31, 'HIGH', 88.40, 'High Risk of Bovine Respiratory Infection', 'v1.0', '2026-08-04 08:05:00'),
(4, 14, 32, 'HIGH', 89.90, 'High Risk of Persistent Respiratory Distress', 'v1.0', '2026-08-07 08:05:00'),
(5, 2, 5, 'MEDIUM', 68.20, 'Moderate Risk of Early Stage Fever', 'v1.0', '2026-08-04 08:35:00'),
(6, 2, 6, 'MEDIUM', 65.50, 'Moderate Risk of Respiratory/Fever Symptoms', 'v1.0', '2026-08-07 08:35:00'),
(7, 9, 22, 'MEDIUM', 71.00, 'Moderate Risk of Thermal Stress / Infection', 'v1.0', '2026-08-07 09:05:00'),
(8, 1, 3, 'LOW', 12.30, 'Low Disease Risk - Vitals Baseline Normal', 'v1.0', '2026-08-07 08:05:00'),
(9, 5, 13, 'LOW', 8.50, 'Low Disease Risk - Robust Health Signals', 'v1.0', '2026-08-07 10:05:00'),
(10, 7, 18, 'LOW', 14.10, 'Low Disease Risk - Normal Parameters', 'v1.0', '2026-08-07 08:05:00');

-- ====================================================================
-- 12. SEED HEALTH ALERTS
-- ====================================================================
INSERT INTO health_alerts (alert_id, animal_id, prediction_id, alert_type, severity, message, created_at, status) VALUES
(1, 3, 1, 'AI_HIGH_RISK', 'CRITICAL', 'CRITICAL RISK ALERT: Animal COW-103 exhibits temp 40.2C with 92.5% AI risk score for Mastitis. Immediate vet intervention required.', '2026-08-05 09:06:00', 'ACKNOWLEDGED'),
(2, 14, 3, 'AI_HIGH_RISK', 'HIGH', 'HIGH RISK ALERT: Animal COW-302 shows severe respiratory distress symptoms with 88.4% AI risk score.', '2026-08-04 08:06:00', 'OPEN'),
(3, 2, 5, 'AI_MEDIUM_RISK', 'MEDIUM', 'OBSERVATION ALERT: Animal COW-102 temperature (39.4C) elevated above normal range.', '2026-08-04 08:36:00', 'OPEN'),
(4, 9, 7, 'AI_MEDIUM_RISK', 'MEDIUM', 'OBSERVATION ALERT: Animal BUF-203 appetite drop & temp 39.5C flagged for review.', '2026-08-07 09:06:00', 'OPEN'),
(5, 1, NULL, 'VACCINATION_DUE', 'LOW', 'VACCINATION NOTICE: FMD Vaccine due in 7 days for COW-101.', '2026-08-07 00:00:00', 'OPEN');

-- ====================================================================
-- 13. SEED SENSOR READINGS (IoT Collar & Weight Telemetry)
-- ====================================================================
INSERT INTO sensor_readings (animal_id, sensor_type, sensor_value, unit, recorded_at, device_id) VALUES
(3, 'Temperature', 40.15, '°C', '2026-08-07 09:00:00', 'ESP32-COLLAR-103'),
(3, 'Motion', 12.00, 'Index', '2026-08-07 09:00:00', 'ESP32-COLLAR-103'),
(3, 'Weight', 430.00, 'kg', '2026-08-07 09:00:00', 'HX711-SCALE-01'),
(14, 'Temperature', 40.05, '°C', '2026-08-07 08:00:00', 'ESP32-COLLAR-302'),
(14, 'Motion', 15.00, 'Index', '2026-08-07 08:00:00', 'ESP32-COLLAR-302'),
(1, 'Temperature', 38.40, '°C', '2026-08-07 08:00:00', 'ESP32-COLLAR-101'),
(1, 'Motion', 58.00, 'Index', '2026-08-07 08:00:00', 'ESP32-COLLAR-101'),
(1, 'Weight', 520.00, 'kg', '2026-08-07 08:00:00', 'HX711-SCALE-01');
