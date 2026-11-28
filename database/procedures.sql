-- ====================================================================
-- SmartLivestock Stored Procedures
-- Database: smartlivestock_db
-- Includes parameterized stored procedures for reports and statistics
-- ====================================================================

USE smartlivestock_db;

DELIMITER //

-- --------------------------------------------------------------------
-- PROCEDURE 1: get_animal_health_report
-- Detailed health report for a specific livestock animal
-- --------------------------------------------------------------------
DROP PROCEDURE IF EXISTS get_animal_health_report//

CREATE PROCEDURE get_animal_health_report(IN p_animal_id INT)
BEGIN
    -- 1. General Info & Baseline Vitals
    SELECT 
        l.animal_id,
        l.tag_number,
        l.species,
        l.breed,
        l.gender,
        l.date_of_birth,
        TIMESTAMPDIFF(YEAR, l.date_of_birth, CURDATE()) AS age_years,
        l.current_weight,
        l.status AS health_status,
        f.farm_name,
        u.full_name AS farmer_name
    FROM livestock l
    JOIN farms f ON l.farm_id = f.farm_id
    JOIN users u ON f.farmer_id = u.user_id
    WHERE l.animal_id = p_animal_id;

    -- 2. Recent 10 Health Vitals Records
    SELECT 
        health_record_id,
        recorded_at,
        body_temperature,
        heart_rate,
        activity_level,
        food_intake,
        water_intake,
        weight,
        symptoms,
        notes
    FROM health_records
    WHERE animal_id = p_animal_id
    ORDER BY recorded_at DESC
    LIMIT 10;

    -- 3. AI Risk Prediction History
    SELECT 
        prediction_id,
        predicted_risk,
        risk_score,
        possible_condition,
        model_version,
        prediction_timestamp
    FROM ai_predictions
    WHERE animal_id = p_animal_id
    ORDER BY prediction_timestamp DESC;

    -- 4. Active & Past Treatments
    SELECT 
        t.treatment_id,
        t.treatment_date,
        d.disease_name,
        u.full_name AS veterinarian_name,
        m.medicine_name,
        t.dosage,
        t.duration,
        t.status
    FROM treatments t
    LEFT JOIN diseases d ON t.disease_id = d.disease_id
    LEFT JOIN veterinarians vet ON t.veterinarian_id = vet.veterinarian_id
    LEFT JOIN users u ON vet.user_id = u.user_id
    LEFT JOIN medicines m ON t.medicine_id = m.medicine_id
    WHERE t.animal_id = p_animal_id
    ORDER BY t.treatment_date DESC;
END //

-- --------------------------------------------------------------------
-- PROCEDURE 2: get_animal_disease_history
-- Retrieve all diagnosed diseases, status, and recovery dates for an animal
-- --------------------------------------------------------------------
DROP PROCEDURE IF EXISTS get_animal_disease_history//

CREATE PROCEDURE get_animal_disease_history(IN p_animal_id INT)
BEGIN
    SELECT 
        dh.history_id,
        l.tag_number,
        d.disease_name,
        d.severity,
        dh.diagnosis_date,
        dh.symptoms,
        dh.diagnosis_notes,
        dh.recovery_date,
        dh.status AS disease_status,
        u.full_name AS diagnosed_by_user
    FROM disease_history dh
    JOIN livestock l ON dh.animal_id = l.animal_id
    JOIN diseases d ON dh.disease_id = d.disease_id
    LEFT JOIN users u ON dh.diagnosed_by = u.user_id
    WHERE dh.animal_id = p_animal_id
    ORDER BY dh.diagnosis_date DESC;
END //

-- --------------------------------------------------------------------
-- PROCEDURE 3: get_farm_statistics
-- Returns key aggregate statistics for a given farm ID
-- --------------------------------------------------------------------
DROP PROCEDURE IF EXISTS get_farm_statistics//

CREATE PROCEDURE get_farm_statistics(IN p_farm_id INT)
BEGIN
    SELECT 
        f.farm_id,
        f.farm_name,
        COUNT(DISTINCT l.animal_id) AS total_livestock,
        SUM(CASE WHEN l.status = 'Healthy' THEN 1 ELSE 0 END) AS healthy_count,
        SUM(CASE WHEN l.status = 'Under Observation' THEN 1 ELSE 0 END) AS observation_count,
        SUM(CASE WHEN l.status = 'Sick' THEN 1 ELSE 0 END) AS sick_count,
        SUM(CASE WHEN l.status = 'Recovered' THEN 1 ELSE 0 END) AS recovered_count,
        COUNT(DISTINCT ha.alert_id) AS total_open_alerts,
        COUNT(DISTINCT p.prediction_id) AS total_high_risk_predictions
    FROM farms f
    LEFT JOIN livestock l ON f.farm_id = l.farm_id
    LEFT JOIN health_alerts ha ON l.animal_id = ha.animal_id AND ha.status = 'OPEN'
    LEFT JOIN ai_predictions p ON l.animal_id = p.animal_id AND p.predicted_risk = 'HIGH'
    WHERE f.farm_id = p_farm_id
    GROUP BY f.farm_id, f.farm_name;
END //

DELIMITER ;
