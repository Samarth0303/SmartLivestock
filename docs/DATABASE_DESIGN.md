# SmartLivestock – Comprehensive Database Architecture & Design Document

## 1. Executive Summary
**SmartLivestock** is an AI-powered Livestock Health Monitoring and Disease Risk Management System engineered for modern agricultural management. The underlying database design prioritizes structural integrity, query speed, zero functional redundancies, and normalization up to **3rd Normal Form (3NF)**.

---

## 2. Relational Schema & 3NF Normalization Proof

### 1NF (First Normal Form)
- All columns contain atomic, non-divisible values (e.g., `location`, `symptoms`, `vitals`).
- Every table has a clearly defined Primary Key (`user_id`, `farm_id`, `animal_id`, etc.).
- Repeating groups and multi-valued attributes are eliminated into dedicated junction/child tables (e.g., `feeding_records`, `vaccinations`).

### 2NF (Second Normal Form)
- All non-key attributes are fully functionally dependent on the entire Primary Key.
- Composite key tables (such as junction entities) ensure non-key fields depend on the complete composite relation.

### 3NF (Third Normal Form)
- No transitive dependencies exist.
- Non-key fields do not depend on other non-key fields. For instance:
  - Veterinary specialization and license are segregated into `veterinarians`, depending strictly on `veterinarian_id` / `user_id`.
  - Vaccine details (like recommended dosage intervals) reside in `vaccines`, decoupled from individual `vaccinations` logs.
  - Disease catalog details reside in `diseases`, decoupled from individual diagnostic instances in `disease_history`.

---

## 3. Detailed Data Dictionary

### Table 1: `users`
| Column Name | Data Type | Constraints | Description |
|---|---|---|---|
| `user_id` | INT | PRIMARY KEY, AUTO_INCREMENT | Unique identifier for system user |
| `full_name` | VARCHAR(100) | NOT NULL | User's full name |
| `email` | VARCHAR(120) | NOT NULL, UNIQUE, CHECK | Login email address |
| `password_hash` | VARCHAR(255) | NOT NULL | Bcrypt hashed password |
| `phone` | VARCHAR(20) | NULL | Contact phone number |
| `role` | ENUM | NOT NULL, DEFAULT 'FARMER' | Role: ADMIN, FARMER, VETERINARIAN |
| `created_at` | DATETIME | NOT NULL, DEFAULT NOW() | Record creation timestamp |
| `updated_at` | DATETIME | NOT NULL, DEFAULT NOW() | Record update timestamp |

### Table 2: `farms`
| Column Name | Data Type | Constraints | Description |
|---|---|---|---|
| `farm_id` | INT | PRIMARY KEY, AUTO_INCREMENT | Unique farm identifier |
| `farmer_id` | INT | NOT NULL, FK ➔ users(user_id) | Owning farmer ID |
| `farm_name` | VARCHAR(120) | NOT NULL | Name of the farm |
| `location` | VARCHAR(255) | NOT NULL | Address/landmark |
| `city` | VARCHAR(80) | NOT NULL | City location |
| `state` | VARCHAR(80) | NOT NULL | State location |
| `total_area` | DECIMAL(8,2) | NOT NULL, CHECK (>0) | Farm size in acres |

### Table 3: `livestock`
| Column Name | Data Type | Constraints | Description |
|---|---|---|---|
| `animal_id` | INT | PRIMARY KEY, AUTO_INCREMENT | Unique livestock ID |
| `farm_id` | INT | NOT NULL, FK ➔ farms(farm_id) | Farm location ID |
| `tag_number` | VARCHAR(50) | NOT NULL, UNIQUE | Ear tag / RFID identification code |
| `species` | ENUM | NOT NULL | Species: Cow, Buffalo, Goat, Sheep |
| `breed` | VARCHAR(80) | NOT NULL | Animal breed |
| `gender` | ENUM | NOT NULL | Gender: Male, Female |
| `date_of_birth` | DATE | NOT NULL | Date of birth |
| `current_weight` | DECIMAL(6,2) | NOT NULL, CHECK (>0) | Current weight in kg |
| `status` | ENUM | NOT NULL, DEFAULT 'Healthy' | Health status |

---

## 4. Integrity Constraints & Business Logic

1. **Cascade Behavior**:
   - Deleting a farm cascades deletion to registered livestock.
   - Deleting livestock cascades deletion to health records, feeding records, vaccinations, treatments, predictions, alerts, and IoT readings.
   - Deleting master records (such as `diseases` or `vaccines`) is RESTRICTED if active records exist, preserving audit history.

2. **Automated Triggers**:
   - `trg_after_ai_prediction_insert`: Automatically creates a `HIGH` severity alert in `health_alerts` whenever an AI prediction returns `HIGH` risk.
   - `trg_after_disease_history_insert`: Updates animal status to `Sick` upon diagnosis.
   - `trg_after_disease_history_update`: Updates animal status to `Recovered` upon resolution.

3. **Views & Procedures**:
   - **Views**: `high_risk_animals`, `vaccination_due`, `animal_health_summary`, `active_treatments`.
   - **Procedures**: `get_animal_health_report(id)`, `get_animal_disease_history(id)`, `get_farm_statistics(id)`.

4. **Performance Indexing**:
   - Indexed fields: `tag_number`, `farm_id`, `recorded_at`, `predicted_risk`, `status`, `next_due_date`.
