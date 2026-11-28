-- ====================================================================
-- SmartLivestock Database Views
-- Database: smartlivestock_db
-- Modern SQL views for reporting, dashboards, and analytical queries
-- ====================================================================

USE smartlivestock_db;

-- --------------------------------------------------------------------
-- VIEW 1: high_risk_animals
-- Combines livestock, farm, and latest AI high risk predictions
-- --------------------------------------------------------------------
CREATE OR REPLACE VIEW high_risk_animals AS
SELECT 
    l.animal_id,
    l.tag_number,
    l.species,
    l.breed,
    l.status AS livestock_status,
    f.farm_id,
    f.farm_name,
    u.full_name AS farmer_name,
    p.prediction_id,
    p.predicted_risk,
    p.risk_score,
    p.possible_condition,
    p.prediction_timestamp,
    hr.body_temperature,
    hr.heart_rate,
    hr.symptoms
FROM ai_predictions p
JOIN livestock l ON p.animal_id = l.animal_id
JOIN farms f ON l.farm_id = f.farm_id
JOIN users u ON f.farmer_id = u.user_id
JOIN health_records hr ON p.health_record_id = hr.health_record_id
WHERE p.predicted_risk = 'HIGH'
ORDER BY p.prediction_timestamp DESC;

-- --------------------------------------------------------------------
-- VIEW 2: vaccination_due
-- Identifies upcoming or overdue vaccinations (within 30 days or past due)
-- --------------------------------------------------------------------
CREATE OR REPLACE VIEW vaccination_due AS
SELECT 
    v.vaccination_id,
    l.animal_id,
    l.tag_number,
    l.species,
    l.breed,
    f.farm_id,
    f.farm_name,
    vc.vaccine_id,
    vc.vaccine_name,
    v.vaccination_date AS last_administered,
    v.next_due_date,
    DATEDIFF(v.next_due_date, CURRENT_DATE()) AS days_until_due,
    CASE 
        WHEN DATEDIFF(v.next_due_date, CURRENT_DATE()) < 0 THEN 'OVERDUE'
        WHEN DATEDIFF(v.next_due_date, CURRENT_DATE()) <= 7 THEN 'URGENT (<= 7 Days)'
        ELSE 'UPCOMING'
    END AS urgency_status
FROM vaccinations v
JOIN livestock l ON v.animal_id = l.animal_id
JOIN farms f ON l.farm_id = f.farm_id
JOIN vaccines vc ON v.vaccine_id = vc.vaccine_id
WHERE DATEDIFF(v.next_due_date, CURRENT_DATE()) <= 30
ORDER BY v.next_due_date ASC;

-- --------------------------------------------------------------------
-- VIEW 3: animal_health_summary
-- Provides aggregated health parameters, latest vitals, and diagnosis count
-- --------------------------------------------------------------------
CREATE OR REPLACE VIEW animal_health_summary AS
SELECT 
    l.animal_id,
    l.tag_number,
    l.species,
    l.breed,
    l.gender,
    l.current_weight,
    l.status AS health_status,
    f.farm_name,
    f.city,
    f.state,
    latest_hr.body_temperature AS latest_temperature,
    latest_hr.heart_rate AS latest_heart_rate,
    latest_hr.activity_level AS latest_activity,
    latest_hr.recorded_at AS last_vitals_recorded_at,
    COALESCE(dh_count.total_disease_count, 0) AS total_disease_occurrences,
    COALESCE(active_t.active_treatment_count, 0) AS active_treatments_count
FROM livestock l
JOIN farms f ON l.farm_id = f.farm_id
LEFT JOIN (
    SELECT hr1.*
    FROM health_records hr1
    INNER JOIN (
        SELECT animal_id, MAX(recorded_at) AS max_recorded
        FROM health_records
        GROUP BY animal_id
    ) hr2 ON hr1.animal_id = hr2.animal_id AND hr1.recorded_at = hr2.max_recorded
) latest_hr ON l.animal_id = latest_hr.animal_id
LEFT JOIN (
    SELECT animal_id, COUNT(*) AS total_disease_count
    FROM disease_history
    GROUP BY animal_id
) dh_count ON l.animal_id = dh_count.animal_id
LEFT JOIN (
    SELECT animal_id, COUNT(*) AS active_treatment_count
    FROM treatments
    WHERE status = 'Ongoing'
    GROUP BY animal_id
) active_t ON l.animal_id = active_t.animal_id;

-- --------------------------------------------------------------------
-- VIEW 4: active_treatments
-- Summary of ongoing clinical treatments and attending veterinarians
-- --------------------------------------------------------------------
CREATE OR REPLACE VIEW active_treatments AS
SELECT 
    t.treatment_id,
    t.treatment_date,
    l.animal_id,
    l.tag_number,
    l.species,
    l.breed,
    f.farm_name,
    d.disease_name,
    d.severity AS disease_severity,
    u.full_name AS veterinarian_name,
    vet.license_number AS vet_license,
    m.medicine_name,
    t.dosage,
    t.duration,
    t.treatment_description,
    t.status AS treatment_status
FROM treatments t
JOIN livestock l ON t.animal_id = l.animal_id
JOIN farms f ON l.farm_id = f.farm_id
LEFT JOIN diseases d ON t.disease_id = d.disease_id
LEFT JOIN veterinarians vet ON t.veterinarian_id = vet.veterinarian_id
LEFT JOIN users u ON vet.user_id = u.user_id
LEFT JOIN medicines m ON t.medicine_id = m.medicine_id
WHERE t.status = 'Ongoing'
ORDER BY t.treatment_date DESC;
