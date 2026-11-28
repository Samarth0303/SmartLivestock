# SmartLivestock – Entity-Relationship (ER) Diagram & Schema Documentation

## 1. Overview
The **SmartLivestock** database schema (`smartlivestock_db`) is designed for MySQL 8.0+ adhering to strict **Third Normal Form (3NF)** standards. It maintains high data integrity through primary keys, foreign keys with cascading actions, unique constraints, check constraints, and indexed relations.

---

## 2. Mermaid Entity-Relationship Diagram

```mermaid
erDiagram
    USERS ||--o{ FARMS : "owns (1-to-N)"
    USERS ||--o| VETERINARIANS : "extends profile (1-to-1)"
    FARMS ||--o{ LIVESTOCK : "houses (1-to-N)"
    
    LIVESTOCK ||--o{ HEALTH_RECORDS : "has vitals (1-to-N)"
    LIVESTOCK ||--o{ FEEDING_RECORDS : "has feed logs (1-to-N)"
    LIVESTOCK ||--o{ VACCINATIONS : "receives shots (1-to-N)"
    LIVESTOCK ||--o{ DISEASE_HISTORY : "contracts diseases (1-to-N)"
    LIVESTOCK ||--o{ TREATMENTS : "undergoes treatment (1-to-N)"
    LIVESTOCK ||--o{ AI_PREDICTIONS : "evaluated by ML (1-to-N)"
    LIVESTOCK ||--o{ HEALTH_ALERTS : "triggers alerts (1-to-N)"
    LIVESTOCK ||--o{ SENSOR_READINGS : "transmits IoT telemetry (1-to-N)"

    USERS ||--o{ DISEASE_HISTORY : "diagnoses (1-to-N)"
    USERS ||--o{ VACCINATIONS : "administers (1-to-N)"

    VETERINARIANS ||--o{ TREATMENTS : "prescribes/administers (1-to-N)"

    DISEASES ||--o{ DISEASE_HISTORY : "categorizes diagnosis (1-to-N)"
    DISEASES ||--o{ TREATMENTS : "targeted by treatment (1-to-N)"

    VACCINES ||--o{ VACCINATIONS : "defines vaccine type (1-to-N)"
    MEDICINES ||--o{ TREATMENTS : "prescribed in treatment (1-to-N)"

    HEALTH_RECORDS ||--o| AI_PREDICTIONS : "analyzed by (1-to-1)"
    AI_PREDICTIONS ||--o| HEALTH_ALERTS : "generates risk alert (1-to-1)"

    USERS {
        int user_id PK
        string full_name
        string email UK
        string password_hash
        string phone
        enum role "ADMIN, FARMER, VETERINARIAN"
    }

    FARMS {
        int farm_id PK
        int farmer_id FK
        string farm_name
        string location
        string city
        string state
        decimal total_area
    }

    LIVESTOCK {
        int animal_id PK
        int farm_id FK
        string tag_number UK
        enum species "Cow, Buffalo, Goat, Sheep"
        string breed
        enum gender "Male, Female"
        date date_of_birth
        decimal current_weight
        enum status "Healthy, Under Observation, Sick, Recovered, Inactive"
    }

    VETERINARIANS {
        int veterinarian_id PK
        int user_id FK, UK
        string specialization
        string license_number UK
        int experience_years
    }

    HEALTH_RECORDS {
        int health_record_id PK
        int animal_id FK
        datetime recorded_at
        decimal body_temperature
        int heart_rate
        enum activity_level "LOW, NORMAL, HIGH"
        decimal food_intake
        decimal water_intake
        decimal weight
    }

    FEEDING_RECORDS {
        int feeding_id PK
        int animal_id FK
        datetime feeding_time
        string feed_type
        decimal quantity
        decimal water_quantity
    }

    DISEASES {
        int disease_id PK
        string disease_name UK
        string description
        string common_symptoms
        enum severity "LOW, MEDIUM, HIGH, CRITICAL"
    }

    DISEASE_HISTORY {
        int history_id PK
        int animal_id FK
        int disease_id FK
        int diagnosed_by FK
        date diagnosis_date
        enum status "Active, Recovered, Chronic, Fatal"
    }

    VACCINES {
        int vaccine_id PK
        string vaccine_name UK
        int recommended_interval_days
    }

    VACCINATIONS {
        int vaccination_id PK
        int animal_id FK
        int vaccine_id FK
        int administered_by FK
        date vaccination_date
        date next_due_date
    }

    MEDICINES {
        int medicine_id PK
        string medicine_name UK
        string medicine_type
    }

    TREATMENTS {
        int treatment_id PK
        int animal_id FK
        int veterinarian_id FK
        int disease_id FK
        int medicine_id FK
        date treatment_date
        enum status "Planned, Ongoing, Completed, Discontinued"
    }

    AI_PREDICTIONS {
        int prediction_id PK
        int animal_id FK
        int health_record_id FK
        enum predicted_risk "LOW, MEDIUM, HIGH"
        decimal risk_score
        string possible_condition
    }

    HEALTH_ALERTS {
        int alert_id PK
        int animal_id FK
        int prediction_id FK
        enum severity "LOW, MEDIUM, HIGH, CRITICAL"
        enum status "OPEN, ACKNOWLEDGED, RESOLVED"
    }

    SENSOR_READINGS {
        int sensor_reading_id PK
        int animal_id FK
        string sensor_type
        decimal sensor_value
        string unit
        datetime recorded_at
    }
```

---

## 3. Key Database Relationships

1. **`users` ➔ `farms` (1-to-Many)**: A farmer user can own multiple farms.
2. **`users` ➔ `veterinarians` (1-to-1)**: A veterinarian user has exactly one professional profile record.
3. **`farms` ➔ `livestock` (1-to-Many)**: A farm houses multiple registered livestock animals.
4. **`livestock` ➔ `health_records` (1-to-Many)**: An animal has time-series health observations.
5. **`health_records` ➔ `ai_predictions` (1-to-1)**: Each health measurement generates an AI disease risk assessment.
6. **`ai_predictions` ➔ `health_alerts` (1-to-1/0-to-1)**: High-risk predictions trigger automated health alerts.
7. **`livestock` ➔ `diseases` via `disease_history` (Many-to-Many)**: Tracks history of diseases contracted by animals over time.
8. **`livestock` ➔ `vaccines` via `vaccinations` (Many-to-Many)**: Tracks immunization history and future due dates.
9. **`livestock` ➔ `medicines` via `treatments` (Many-to-Many)**: Tracks clinical treatments prescribed by veterinarians.
