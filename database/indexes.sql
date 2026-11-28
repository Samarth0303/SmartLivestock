-- ====================================================================
-- SmartLivestock Performance Indexes
-- Database: smartlivestock_db
-- Optimization indexes for high-frequency queries, joins, and filters
-- ====================================================================

USE smartlivestock_db;

-- Index on livestock tag number (fast animal lookup by farmer/vet)
CREATE INDEX idx_livestock_tag ON livestock(tag_number);

-- Index on livestock farm association (joining livestock with farm)
CREATE INDEX idx_livestock_farm ON livestock(farm_id);

-- Index on livestock species and status (filtering dashboard lists)
CREATE INDEX idx_livestock_species_status ON livestock(species, status);

-- Index on health records animal ID (retrieving health history for an animal)
CREATE INDEX idx_health_records_animal ON health_records(animal_id);

-- Index on health records recorded timestamp (filtering time-series trends)
CREATE INDEX idx_health_records_recorded_at ON health_records(recorded_at);

-- Composite index on health records (animal ID + recorded_at for fast time range queries)
CREATE INDEX idx_health_records_animal_date ON health_records(animal_id, recorded_at DESC);

-- Index on AI predictions animal ID
CREATE INDEX idx_ai_predictions_animal ON ai_predictions(animal_id);

-- Index on AI predictions predicted risk level (filtering high risk animals)
CREATE INDEX idx_ai_predictions_risk ON ai_predictions(predicted_risk);

-- Index on health alerts status (filtering OPEN / ACKNOWLEDGED / RESOLVED alerts)
CREATE INDEX idx_health_alerts_status ON health_alerts(status);

-- Index on vaccinations next due date (querying upcoming vaccinations)
CREATE INDEX idx_vaccinations_due_date ON vaccinations(next_due_date);

-- Index on disease history animal ID and status
CREATE INDEX idx_disease_history_animal_status ON disease_history(animal_id, status);

-- Index on treatments animal ID and status
CREATE INDEX idx_treatments_animal_status ON treatments(animal_id, status);
