-- ====================================================================
-- SmartLivestock Database Triggers
-- Database: smartlivestock_db
-- Automated business logic triggers for health alert generation and status synchronization
-- ====================================================================

USE smartlivestock_db;

DELIMITER //

-- --------------------------------------------------------------------
-- TRIGGER 1: trg_after_ai_prediction_insert
-- Automatically generates a high-severity health alert when an AI prediction
-- yields HIGH risk.
-- --------------------------------------------------------------------
DROP TRIGGER IF EXISTS trg_after_ai_prediction_insert//

CREATE TRIGGER trg_after_ai_prediction_insert
AFTER INSERT ON ai_predictions
FOR EACH ROW
BEGIN
    IF NEW.predicted_risk = 'HIGH' THEN
        INSERT INTO health_alerts (
            animal_id,
            prediction_id,
            alert_type,
            severity,
            message,
            created_at,
            status
        ) VALUES (
            NEW.animal_id,
            NEW.prediction_id,
            'AI_HIGH_RISK',
            'HIGH',
            CONCAT('AUTOMATED ALERT: AI model predicted HIGH disease risk (', 
                   NEW.risk_score, '% confidence). Possible condition: ', 
                   NEW.possible_condition, '. Veterinary attention recommended.'),
            NOW(),
            'OPEN'
        );
        
        -- Also automatically set animal status to 'Under Observation' if currently 'Healthy'
        UPDATE livestock
        SET status = 'Under Observation'
        WHERE animal_id = NEW.animal_id AND status = 'Healthy';
    END IF;
END//

-- --------------------------------------------------------------------
-- TRIGGER 2: trg_after_disease_history_insert
-- Automatically updates livestock status to 'Sick' when an active disease is diagnosed.
-- --------------------------------------------------------------------
DROP TRIGGER IF EXISTS trg_after_disease_history_insert//

CREATE TRIGGER trg_after_disease_history_insert
AFTER INSERT ON disease_history
FOR EACH ROW
BEGIN
    IF NEW.status = 'Active' THEN
        UPDATE livestock
        SET status = 'Sick'
        WHERE animal_id = NEW.animal_id;
    END IF;
END//

-- --------------------------------------------------------------------
-- TRIGGER 3: trg_after_disease_history_update
-- Automatically updates livestock status when disease status changes to Recovered
-- --------------------------------------------------------------------
DROP TRIGGER IF EXISTS trg_after_disease_history_update//

CREATE TRIGGER trg_after_disease_history_update
AFTER UPDATE ON disease_history
FOR EACH ROW
BEGIN
    IF NEW.status = 'Recovered' AND OLD.status != 'Recovered' THEN
        -- Check if animal has any remaining active diseases
        IF NOT EXISTS (
            SELECT 1 FROM disease_history 
            WHERE animal_id = NEW.animal_id AND status = 'Active' AND history_id != NEW.history_id
        ) THEN
            UPDATE livestock
            SET status = 'Recovered'
            WHERE animal_id = NEW.animal_id;
        END IF;
    END IF;
END//

-- --------------------------------------------------------------------
-- TRIGGER 4: trg_users_before_update
-- Maintains explicit updated_at timestamp on users table
-- --------------------------------------------------------------------
DROP TRIGGER IF EXISTS trg_users_before_update//

CREATE TRIGGER trg_users_before_update
BEFORE UPDATE ON users
FOR EACH ROW
BEGIN
    SET NEW.updated_at = NOW();
END//

DELIMITER ;
