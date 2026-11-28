-- ====================================================================
-- SmartLivestock DBMS Course Demonstration Queries
-- Database: smartlivestock_db
-- Demonstrates required SQL features with clear commentary for DBMS evaluation
-- ====================================================================

USE smartlivestock_db;

-- ====================================================================
-- 1. INSERT STATEMENT
-- Demonstrates inserting a new livestock health observation.
-- ====================================================================
INSERT INTO health_records 
(animal_id, recorded_at, body_temperature, heart_rate, activity_level, food_intake, water_intake, weight, symptoms, notes)
VALUES 
(1, NOW(), 38.6, 66, 'NORMAL', 14.8, 46.0, 521.0, 'No adverse symptoms', 'Routine afternoon checkup');

-- ====================================================================
-- 2. SELECT WITH WHERE, ORDER BY, AND DISTINCT
-- Demonstrates filtering livestock by species and weight, ordering by weight descending,
-- and retrieving distinct species present in the database.
-- ====================================================================
SELECT DISTINCT species FROM livestock;

SELECT tag_number, species, breed, current_weight, status
FROM livestock
WHERE species = 'Cow' AND current_weight > 450.00
ORDER BY current_weight DESC;

-- ====================================================================
-- 3. UPDATE STATEMENT WITH WHERE
-- Demonstrates updating animal status and current weight following vet recovery.
-- ====================================================================
UPDATE livestock
SET status = 'Healthy', current_weight = 488.00
WHERE tag_number = 'COW-102';

-- ====================================================================
-- 4. DELETE STATEMENT WITH CONSTRAINTS
-- Demonstrates deleting a resolved health alert record older than a specific date.
-- ====================================================================
DELETE FROM health_alerts
WHERE status = 'RESOLVED' AND created_at < DATE_SUB(NOW(), INTERVAL 30 DAY);

-- ====================================================================
-- 5. AGGREGATE FUNCTIONS, GROUP BY, AND HAVING
-- Demonstrates COUNT, AVG, MAX, MIN, SUM aggregate functions grouped by farm,
-- filtered using HAVING clause to select farms with average animal weight > 400kg.
-- ====================================================================
SELECT 
    f.farm_name,
    COUNT(l.animal_id) AS total_animals,
    ROUND(AVG(l.current_weight), 2) AS avg_weight_kg,
    MAX(l.current_weight) AS max_weight_kg,
    MIN(l.current_weight) AS min_weight_kg
FROM farms f
JOIN livestock l ON f.farm_id = l.farm_id
GROUP BY f.farm_id, f.farm_name
HAVING AVG(l.current_weight) > 400.00
ORDER BY avg_weight_kg DESC;

-- ====================================================================
-- 6. INNER JOIN & LEFT JOIN & RIGHT JOIN
-- Demonstrates multi-table joins linking livestock, farm, owner, and optional AI prediction.
-- ====================================================================
-- INNER JOIN: Fetching health records alongside animal tag and farm name
SELECT 
    hr.health_record_id,
    l.tag_number,
    f.farm_name,
    hr.body_temperature,
    hr.heart_rate,
    hr.recorded_at
FROM health_records hr
INNER JOIN livestock l ON hr.animal_id = l.animal_id
INNER JOIN farms f ON l.farm_id = f.farm_id
ORDER BY hr.recorded_at DESC
LIMIT 10;

-- LEFT JOIN: Fetching all livestock and their latest AI predictions (even if no prediction exists)
SELECT 
    l.tag_number,
    l.species,
    l.status,
    p.predicted_risk,
    p.risk_score,
    p.possible_condition
FROM livestock l
LEFT JOIN ai_predictions p ON l.animal_id = p.animal_id
ORDER BY p.risk_score DESC;

-- RIGHT JOIN: Fetching all diseases and any matching treatment records
SELECT 
    d.disease_name,
    d.severity,
    t.treatment_id,
    t.treatment_description,
    t.status AS treatment_status
FROM treatments t
RIGHT JOIN diseases d ON t.disease_id = d.disease_id;

-- ====================================================================
-- 7. SUBQUERIES (Nested SQL Queries)
-- Demonstrates scalar and correlated subqueries.
-- Query: Find animals whose body temperature exceeds the average body temperature of their species.
-- ====================================================================
SELECT 
    l.tag_number,
    l.species,
    hr.body_temperature,
    hr.recorded_at
FROM health_records hr
JOIN livestock l ON hr.animal_id = l.animal_id
WHERE hr.body_temperature > (
    SELECT AVG(hr_inner.body_temperature)
    FROM health_records hr_inner
    JOIN livestock l_inner ON hr_inner.animal_id = l_inner.animal_id
    WHERE l_inner.species = l.species
)
ORDER BY hr.body_temperature DESC;

-- ====================================================================
-- 8. CASE CONDITIONAL EXPRESSIONS
-- Categorizing health risk based on temperature ranges.
-- ====================================================================
SELECT 
    l.tag_number,
    hr.body_temperature,
    CASE 
        WHEN hr.body_temperature >= 40.0 THEN 'CRITICAL FEVER'
        WHEN hr.body_temperature >= 39.2 THEN 'ELEVATED FEVER'
        WHEN hr.body_temperature BETWEEN 38.0 AND 39.1 THEN 'NORMAL Baseline'
        ELSE 'SUB-NORMAL / HYPOTHERMIA'
    END AS temp_category
FROM health_records hr
JOIN livestock l ON hr.animal_id = l.animal_id
ORDER BY hr.body_temperature DESC;

-- ====================================================================
-- 9. TRANSACTION DEMONSTRATION
-- Demonstrates atomic ACID transaction: Add Treatment + Update Disease History + Update Livestock Status.
-- ====================================================================
START TRANSACTION;

-- Step 1: Insert new clinical treatment record
INSERT INTO treatments (animal_id, veterinarian_id, disease_id, treatment_date, treatment_description, medicine_id, dosage, duration, status, notes)
VALUES (3, 1, 3, CURDATE(), 'Administration of Ceftriaxone & udder warm compress', 3, '3g IV daily', '5 days', 'Ongoing', 'Quarantine protocol initialized');

-- Step 2: Ensure disease history record exists or status updated
UPDATE disease_history
SET status = 'Active', diagnosis_notes = 'Vet verified active mastitis infection during morning visit.'
WHERE animal_id = 3 AND disease_id = 3;

-- Step 3: Update animal overall health status
UPDATE livestock
SET status = 'Sick'
WHERE animal_id = 3;

-- Commit the transaction to save changes atomically
COMMIT;

-- ====================================================================
-- 10. CALLING STORED PROCEDURES & VIEW QUERIES
-- ====================================================================
-- Query high_risk_animals view
SELECT * FROM high_risk_animals;

-- Query vaccination_due view
SELECT * FROM vaccination_due;

-- Call stored procedure for Farm 1 statistics
CALL get_farm_statistics(1);

-- Call stored procedure for Animal 3 health report
CALL get_animal_health_report(3);
