-- ====================================================================
-- SmartLivestock Database Schema
-- Database: smartlivestock_db
-- Target DB: MySQL 8.0+
-- Standard: Normalized up to 3NF
-- ====================================================================

CREATE DATABASE IF NOT EXISTS smartlivestock_db;
USE smartlivestock_db;

-- Disable Foreign Key Checks during Table Creation
SET FOREIGN_KEY_CHECKS = 0;

-- Drop Existing Tables for Clean Creation
DROP TABLE IF EXISTS sensor_readings;
DROP TABLE IF EXISTS health_alerts;
DROP TABLE IF EXISTS ai_predictions;
DROP TABLE IF EXISTS treatments;
DROP TABLE IF EXISTS medicines;
DROP TABLE IF EXISTS vaccinations;
DROP TABLE IF EXISTS vaccines;
DROP TABLE IF EXISTS disease_history;
DROP TABLE IF EXISTS diseases;
DROP TABLE IF EXISTS feeding_records;
DROP TABLE IF EXISTS health_records;
DROP TABLE IF EXISTS veterinarians;
DROP TABLE IF EXISTS livestock;
DROP TABLE IF EXISTS farms;
DROP TABLE IF EXISTS users;

SET FOREIGN_KEY_CHECKS = 1;

-- ====================================================================
-- 1. USERS TABLE
-- Stores credentials and user profile information across 3 roles: ADMIN, FARMER, VETERINARIAN
-- ====================================================================
CREATE TABLE users (
    user_id INT AUTO_INCREMENT PRIMARY KEY,
    full_name VARCHAR(100) NOT NULL,
    email VARCHAR(120) NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    phone VARCHAR(20),
    role ENUM('ADMIN', 'FARMER', 'VETERINARIAN') NOT NULL DEFAULT 'FARMER',
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    CONSTRAINT chk_email_format CHECK (email LIKE '%@%.%')
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ====================================================================
-- 2. FARMS TABLE
-- Stores farm location and details. One farmer can own multiple farms (1-to-N).
-- ====================================================================
CREATE TABLE farms (
    farm_id INT AUTO_INCREMENT PRIMARY KEY,
    farmer_id INT NOT NULL,
    farm_name VARCHAR(120) NOT NULL,
    location VARCHAR(255) NOT NULL,
    city VARCHAR(80) NOT NULL,
    state VARCHAR(80) NOT NULL,
    total_area DECIMAL(8, 2) NOT NULL COMMENT 'Area in acres',
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (farmer_id) REFERENCES users(user_id) ON DELETE CASCADE ON UPDATE CASCADE,
    CONSTRAINT chk_farm_area CHECK (total_area > 0)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ====================================================================
-- 3. LIVESTOCK TABLE
-- Master registry of animals residing on farms.
-- ====================================================================
CREATE TABLE livestock (
    animal_id INT AUTO_INCREMENT PRIMARY KEY,
    farm_id INT NOT NULL,
    tag_number VARCHAR(50) NOT NULL UNIQUE,
    species ENUM('Cow', 'Buffalo', 'Goat', 'Sheep') NOT NULL,
    breed VARCHAR(80) NOT NULL,
    gender ENUM('Male', 'Female') NOT NULL,
    date_of_birth DATE NOT NULL,
    current_weight DECIMAL(6, 2) NOT NULL COMMENT 'Weight in kg',
    status ENUM('Healthy', 'Under Observation', 'Sick', 'Recovered', 'Inactive') NOT NULL DEFAULT 'Healthy',
    acquisition_date DATE NOT NULL,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (farm_id) REFERENCES farms(farm_id) ON DELETE CASCADE ON UPDATE CASCADE,
    CONSTRAINT chk_weight CHECK (current_weight > 0)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ====================================================================
-- 4. VETERINARIANS TABLE
-- Extends user details for VETERINARIAN role (1-to-1 relationship with users).
-- ====================================================================
CREATE TABLE veterinarians (
    veterinarian_id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL UNIQUE,
    specialization VARCHAR(100) NOT NULL,
    license_number VARCHAR(50) NOT NULL UNIQUE,
    experience_years INT NOT NULL DEFAULT 0,
    FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE CASCADE ON UPDATE CASCADE,
    CONSTRAINT chk_experience CHECK (experience_years >= 0)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ====================================================================
-- 5. HEALTH RECORDS TABLE
-- Periodic observation logs for livestock vitals.
-- ====================================================================
CREATE TABLE health_records (
    health_record_id INT AUTO_INCREMENT PRIMARY KEY,
    animal_id INT NOT NULL,
    recorded_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    body_temperature DECIMAL(4, 2) NOT NULL COMMENT 'Temperature in Celsius',
    heart_rate INT NOT NULL COMMENT 'BPM',
    activity_level ENUM('LOW', 'NORMAL', 'HIGH') NOT NULL DEFAULT 'NORMAL',
    food_intake DECIMAL(5, 2) NOT NULL COMMENT 'Daily food intake in kg',
    water_intake DECIMAL(5, 2) NOT NULL COMMENT 'Daily water intake in Liters',
    weight DECIMAL(6, 2) NOT NULL COMMENT 'Weight in kg',
    symptoms TEXT,
    notes TEXT,
    FOREIGN KEY (animal_id) REFERENCES livestock(animal_id) ON DELETE CASCADE ON UPDATE CASCADE,
    CONSTRAINT chk_temp CHECK (body_temperature BETWEEN 30.0 AND 45.0),
    CONSTRAINT chk_bpm CHECK (heart_rate BETWEEN 30 AND 220)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ====================================================================
-- 6. FEEDING RECORDS TABLE
-- Detailed logs for livestock nutrition and feed schedules.
-- ====================================================================
CREATE TABLE feeding_records (
    feeding_id INT AUTO_INCREMENT PRIMARY KEY,
    animal_id INT NOT NULL,
    feeding_time DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    feed_type VARCHAR(100) NOT NULL,
    quantity DECIMAL(5, 2) NOT NULL COMMENT 'Quantity in kg',
    water_quantity DECIMAL(5, 2) NOT NULL DEFAULT 0.00 COMMENT 'Water quantity in L',
    notes TEXT,
    FOREIGN KEY (animal_id) REFERENCES livestock(animal_id) ON DELETE CASCADE ON UPDATE CASCADE,
    CONSTRAINT chk_feed_qty CHECK (quantity > 0)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ====================================================================
-- 7. DISEASE MASTER TABLE
-- Master catalog of known livestock diseases and severity.
-- ====================================================================
CREATE TABLE diseases (
    disease_id INT AUTO_INCREMENT PRIMARY KEY,
    disease_name VARCHAR(100) NOT NULL UNIQUE,
    description TEXT,
    common_symptoms TEXT,
    severity ENUM('LOW', 'MEDIUM', 'HIGH', 'CRITICAL') NOT NULL DEFAULT 'MEDIUM'
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ====================================================================
-- 8. DISEASE HISTORY TABLE
-- Historical diagnostic logs for individual animals.
-- Junction / Historical entity linking livestock, diseases, and users (vet/farmer).
-- ====================================================================
CREATE TABLE disease_history (
    history_id INT AUTO_INCREMENT PRIMARY KEY,
    animal_id INT NOT NULL,
    disease_id INT NOT NULL,
    diagnosed_by INT,
    diagnosis_date DATE NOT NULL,
    symptoms TEXT,
    diagnosis_notes TEXT,
    recovery_date DATE,
    status ENUM('Active', 'Recovered', 'Chronic', 'Fatal') NOT NULL DEFAULT 'Active',
    FOREIGN KEY (animal_id) REFERENCES livestock(animal_id) ON DELETE CASCADE ON UPDATE CASCADE,
    FOREIGN KEY (disease_id) REFERENCES diseases(disease_id) ON DELETE RESTRICT ON UPDATE CASCADE,
    FOREIGN KEY (diagnosed_by) REFERENCES users(user_id) ON DELETE SET NULL ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ====================================================================
-- 9. VACCINES MASTER TABLE
-- Master list of vaccines and dosage schedules.
-- ====================================================================
CREATE TABLE vaccines (
    vaccine_id INT AUTO_INCREMENT PRIMARY KEY,
    vaccine_name VARCHAR(100) NOT NULL UNIQUE,
    description TEXT,
    recommended_interval_days INT NOT NULL DEFAULT 365
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ====================================================================
-- 10. VACCINATIONS TABLE
-- Immunization records for livestock.
-- ====================================================================
CREATE TABLE vaccinations (
    vaccination_id INT AUTO_INCREMENT PRIMARY KEY,
    animal_id INT NOT NULL,
    vaccine_id INT NOT NULL,
    administered_by INT,
    vaccination_date DATE NOT NULL,
    next_due_date DATE NOT NULL,
    notes TEXT,
    FOREIGN KEY (animal_id) REFERENCES livestock(animal_id) ON DELETE CASCADE ON UPDATE CASCADE,
    FOREIGN KEY (vaccine_id) REFERENCES vaccines(vaccine_id) ON DELETE RESTRICT ON UPDATE CASCADE,
    FOREIGN KEY (administered_by) REFERENCES users(user_id) ON DELETE SET NULL ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ====================================================================
-- 11. MEDICINES MASTER TABLE
-- Catalog of pharmaceutical drugs and treatments.
-- ====================================================================
CREATE TABLE medicines (
    medicine_id INT AUTO_INCREMENT PRIMARY KEY,
    medicine_name VARCHAR(100) NOT NULL UNIQUE,
    medicine_type VARCHAR(50) NOT NULL COMMENT 'Antibiotic, Vaccine, Analgesic, Supplement, etc.',
    description TEXT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ====================================================================
-- 12. TREATMENTS TABLE
-- Active and past clinical treatment regimens prescribed by veterinarians.
-- ====================================================================
CREATE TABLE treatments (
    treatment_id INT AUTO_INCREMENT PRIMARY KEY,
    animal_id INT NOT NULL,
    veterinarian_id INT,
    disease_id INT,
    treatment_date DATE NOT NULL,
    treatment_description TEXT NOT NULL,
    medicine_id INT,
    dosage VARCHAR(100),
    duration VARCHAR(50) COMMENT 'e.g. 5 days, 2 weeks',
    status ENUM('Planned', 'Ongoing', 'Completed', 'Discontinued') NOT NULL DEFAULT 'Ongoing',
    notes TEXT,
    FOREIGN KEY (animal_id) REFERENCES livestock(animal_id) ON DELETE CASCADE ON UPDATE CASCADE,
    FOREIGN KEY (veterinarian_id) REFERENCES veterinarians(veterinarian_id) ON DELETE SET NULL ON UPDATE CASCADE,
    FOREIGN KEY (disease_id) REFERENCES diseases(disease_id) ON DELETE SET NULL ON UPDATE CASCADE,
    FOREIGN KEY (medicine_id) REFERENCES medicines(medicine_id) ON DELETE SET NULL ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ====================================================================
-- 13. AI PREDICTIONS TABLE
-- Stores machine learning disease-risk output derived from health observations.
-- DISCLAIMER: AI output is a risk estimate for monitoring purposes, not a diagnosis.
-- ====================================================================
CREATE TABLE ai_predictions (
    prediction_id INT AUTO_INCREMENT PRIMARY KEY,
    animal_id INT NOT NULL,
    health_record_id INT NOT NULL,
    predicted_risk ENUM('LOW', 'MEDIUM', 'HIGH') NOT NULL,
    risk_score DECIMAL(5, 2) NOT NULL COMMENT 'Confidence score between 0.00 and 100.00',
    possible_condition VARCHAR(120) NOT NULL,
    model_version VARCHAR(20) NOT NULL DEFAULT 'v1.0',
    prediction_timestamp DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (animal_id) REFERENCES livestock(animal_id) ON DELETE CASCADE ON UPDATE CASCADE,
    FOREIGN KEY (health_record_id) REFERENCES health_records(health_record_id) ON DELETE CASCADE ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ====================================================================
-- 14. HEALTH ALERTS TABLE
-- Stores automated or manual alerts triggered by high risk or abnormal vitals.
-- ====================================================================
CREATE TABLE health_alerts (
    alert_id INT AUTO_INCREMENT PRIMARY KEY,
    animal_id INT NOT NULL,
    prediction_id INT,
    alert_type VARCHAR(50) NOT NULL DEFAULT 'RISK_ALERT',
    severity ENUM('LOW', 'MEDIUM', 'HIGH', 'CRITICAL') NOT NULL DEFAULT 'HIGH',
    message TEXT NOT NULL,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    resolved_at DATETIME,
    status ENUM('OPEN', 'ACKNOWLEDGED', 'RESOLVED') NOT NULL DEFAULT 'OPEN',
    FOREIGN KEY (animal_id) REFERENCES livestock(animal_id) ON DELETE CASCADE ON UPDATE CASCADE,
    FOREIGN KEY (prediction_id) REFERENCES ai_predictions(prediction_id) ON DELETE SET NULL ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ====================================================================
-- 15. SENSOR READINGS TABLE
-- IoT telemetry data from wearability collars/devices (ESP32, DS18B20, MPU6050, Load Cell).
-- ====================================================================
CREATE TABLE sensor_readings (
    sensor_reading_id INT AUTO_INCREMENT PRIMARY KEY,
    animal_id INT NOT NULL,
    sensor_type VARCHAR(50) NOT NULL COMMENT 'Temperature, Motion, Weight',
    sensor_value DECIMAL(8, 2) NOT NULL,
    unit VARCHAR(20) NOT NULL COMMENT '°C, Index, kg',
    recorded_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    device_id VARCHAR(50) NOT NULL,
    FOREIGN KEY (animal_id) REFERENCES livestock(animal_id) ON DELETE CASCADE ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
