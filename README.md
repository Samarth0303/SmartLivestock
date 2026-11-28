# SmartLivestock: AI-Powered Livestock Health Monitoring & DBMS Platform

[![FastAPI](https://img.shields.io/badge/Backend-FastAPI-009688.svg?style=flat&logo=fastapi)](https://fastapi.tiangolo.com/)
[![React](https://img.shields.io/badge/Frontend-React_19-61DAFB.svg?style=flat&logo=react)](https://react.dev/)
[![Tailwind CSS](https://img.shields.io/badge/Styling-Tailwind_CSS_v4-38B2AC.svg?style=flat&logo=tailwind-css)](https://tailwindcss.com/)
[![SQLite/MySQL](https://img.shields.io/badge/Database-MySQL_%7C_SQLite-4479A1.svg?style=flat&logo=mysql)](https://www.mysql.com/)
[![TensorFlow](https://img.shields.io/badge/Deep_Learning-TensorFlow_%7C_Keras-FF6F00.svg?style=flat&logo=tensorflow)](https://tensorflow.org/)
[![Scikit-Learn](https://img.shields.io/badge/ML-Scikit--Learn-F7931E.svg?style=flat&logo=scikit-learn)](https://scikit-learn.org/)
[![PWA](https://img.shields.io/badge/PWA-Offline--First_Dexie.js-5A0FC8.svg?style=flat)](https://dexie.org/)

An enterprise-grade, offline-first Database Management System (DBMS) and AI decision-support platform designed for modern farm operations, livestock tracking, veterinary diagnostics, and rural agricultural accessibility.

---

## Table of Contents
1. [Problem Statement](#problem-statement)
2. [Proposed Solution](#proposed-solution)
3. [Key Features](#key-features)
4. [Technology Stack](#technology-stack)
5. [System Architecture](#system-architecture)
6. [Project Directory Structure](#project-directory-structure)
7. [Database Architecture & 3NF Schema](#database-architecture--3nf-schema)
8. [Role-Based Access Control (RBAC)](#role-based-access-control-rbac)
9. [Offline-First Architecture & Sync Engine](#offline-first-architecture--sync-engine)
10. [AI & Machine Learning Subsystems](#ai--machine-learning-subsystems)
    - [Vitals Calculator & Random Forest Model](#1-vitals-calculator--random-forest-risk-predictor)
    - [Image-Based Computer Vision Screening](#2-image-based-livestock-disease-screening)
11. [Multilingual Accessibility & Voice Narration](#multilingual-accessibility--voice-narration)
12. [Prerequisites & Environment Setup](#prerequisites--environment-setup)
13. [Installation & Setup Guide](#installation--setup-guide)
    - [1. Backend Setup](#1-backend-setup)
    - [2. Frontend Setup](#2-frontend-setup)
    - [3. Machine Learning Microservice Setup](#3-machine-learning-microservice-setup)
14. [Running the Entire Platform](#running-the-entire-platform)
15. [REST API Documentation & Endpoints](#rest-api-documentation--endpoints)
16. [Verified Model Performance Metrics](#verified-model-performance-metrics)
17. [Testing Instructions](#testing-instructions)
18. [Limitations](#limitations)
19. [Future Roadmap](#future-roadmap)
20. [Academic Course Information](#academic-course-information)
21. [Contributors](#contributors)

---

## Problem Statement
Livestock farming forms the backbone of rural agricultural economies. However, smallholder and commercial farmers face critical operational hurdles:
- **Delayed Disease Detection**: Illnesses like Foot-and-Mouth Disease (FMD) and Lumpy Skin Disease (LSD) propagate rapidly, causing catastrophic animal loss and financial devastation before clinical veterinarians arrive.
- **Intermittent Rural Connectivity**: Farms frequently operate in areas with unstable or non-existent cellular coverage, rendering traditional cloud-only agricultural platforms unusable.
- **Fragmented Health Records**: Vaccination logs, nutritional records, medical treatments, and telemetry are maintained on paper or disparate spreadsheets.
- **Linguistic and Digital Literacy Barriers**: Most software is in English, locking out rural farmers fluent in regional languages like Hindi and Marathi.

---

## Proposed Solution
**SmartLivestock** is a full-stack, AI-integrated DBMS platform combining:
1. **Normalized Relational Data Layer (3NF)**: Manages multi-tenant farms, animals, clinical vitals, treatments, and IoT telemetry across MySQL and SQLite.
2. **Offline-First Synchronization (Dexie.js + IndexedDB)**: Enables full creation and editing of animal records, health vitals, and logs offline, queueing mutations and syncing seamlessly with idempotent resolution upon reconnection.
3. **Dual-Stage AI Diagnostic Intelligence**:
   - *Vital Sign Risk Estimator*: An ensemble Random Forest classifier predicting health risk states (LOW, MEDIUM, HIGH) with specific condition suggestions from physiological parameters.
   - *Computer Vision Screening*: MobileNetV2 and YOLOv8 models screening cow, buffalo, goat, and poultry images for infectious diseases.
4. **Accessible Multilingual Interface**: Seamless instant translation across English, Hindi (हिंदी), and Marathi (मराठी) with Web Speech API text-to-speech narration.

---

## Key Features

- **Multi-Tenant Farm & Animal Registry**: Supports multi-farm isolation, breed profiles, ear-tag tracking, and status monitoring across Cows, Buffaloes, Goats, Sheep, and Poultry.
- **Clinical Vital Vitals & Nutrition Logging**: Tracks body temperature, heart rate, feeding regimens, water intake, weight changes, and activity levels.
- **Vitals Risk Calculator**: Real-time interactive vital-sign scoring delivering confidence percentages, risk classifications, and condition insights.
- **Visual Image Screening**: Classifies bovine and poultry conditions including Foot-and-Mouth Disease, Lumpy Skin Disease, and Healthy baselines.
- **Offline Mutation Queue with Idempotency**: Zero data loss during network dropouts; queue-based background replay using client UUID deduplication.
- **Bilingual Regional Audio Assistance**: Voice playback for farmers in Hindi and Marathi with interactive playback controls (Listen, Pause, Resume, Stop).
- **Automated Health Alerts**: System-triggered alerts generated automatically when predictive risk crosses critical thresholds.

---

## Technology Stack

| Layer | Technologies |
|---|---|
| **Frontend UI** | React 19, Vite 8, Tailwind CSS v4, Lucide React, Recharts |
| **Offline Cache** | Dexie.js (IndexedDB wrapper), Service Worker (Vite PWA) |
| **Backend API** | FastAPI, Python 3.11+, Uvicorn, Pydantic v2 |
| **ORM & Database** | SQLAlchemy 2.0, PyMySQL, SQLite3 (Local dev fallback) |
| **Security & Auth** | OAuth2 Bearer, Passlib (Bcrypt), Python-Jose (JWT HS256) |
| **Machine Learning** | Scikit-Learn (Random Forest), TensorFlow 2.15 / Keras, Ultralytics YOLOv8 |
| **Audio / TTS** | Web Speech API (`SpeechSynthesis`, `SpeechSynthesisUtterance`) |

---

## System Architecture

```
┌────────────────────────────────────────────────────────────────────────┐
│                          CLIENT APPLICATION                            │
│  React 19 SPA + PWA Service Worker + Tailwind CSS v4                   │
│                                                                        │
│  ┌───────────────────────┐             ┌────────────────────────────┐  │
│  │ Multilingual UI       │             │ Offline Engine             │  │
│  │ English, Hindi,       │             │ Dexie.js (IndexedDB)       │  │
│  │ Marathi + Voice TTS   │             │ Mutation Queue + Cache     │  │
│  └───────────────────────┘             └─────────────┬──────────────┘  │
└──────────────────────────────────────────────────────┼─────────────────┘
                                                       │ HTTPS / REST JSON
                                                       ▼
┌────────────────────────────────────────────────────────────────────────┐
│                          FASTAPI BACKEND                               │
│                                                                        │
│  ┌───────────────────────┐             ┌────────────────────────────┐  │
│  │ Authentication        │             │ Sync & Idempotency Engine  │  │
│  │ JWT Bearer + RBAC     │             │ UUID Collision Prevention  │  │
│  └───────────────────────┘             └────────────────────────────┘  │
│                                                                        │
│  ┌──────────────────────────────────────────────────────────────────┐  │
│  │ Relational ORM (SQLAlchemy 2.0)                                  │  │
│  │ MySQL 8.0+ (Production) ◄── Auto-Fallback ──► SQLite (Local Dev) │  │
│  └──────────────────────────────────────────────────────────────────┘  │
└──────────────────────────────────┬─────────────────────────────────────┘
                                   │
                                   ▼
┌────────────────────────────────────────────────────────────────────────┐
│                        AI / MACHINE LEARNING                           │
│                                                                        │
│  ┌───────────────────────────────────┐ ┌────────────────────────────┐  │
│  │ Tabular Vitals Risk Engine        │ │ Computer Vision Service    │  │
│  │ Random Forest Classifier (10-deep)│ │ MobileNetV2 + YOLOv8n      │  │
│  │ Body Temp, Heart Rate, Intake...  │ │ Cow / Poultry Disease Spec │  │
│  └───────────────────────────────────┘ └────────────────────────────┘  │
└────────────────────────────────────────────────────────────────────────┘
```

---

## Project Directory Structure

```
dbms cp/
├── backend/                        # FastAPI application server
│   ├── app/
│   │   ├── auth/                   # Security, JWT tokens, and password hashing
│   │   ├── database/               # Database connection and engine routing
│   │   ├── models/                 # SQLAlchemy 3NF relational models
│   │   ├── routers/                # REST endpoints (auth, livestock, sync, etc.)
│   │   ├── schemas/                # Pydantic request/response schemas
│   │   ├── services/               # Image classification and offline sync helpers
│   │   └── main.py                 # FastAPI application factory and lifecycle
│   ├── requirements.txt            # Python dependencies for backend
│   ├── setup_db.py                 # Schema creator, migration engine, and seeder
│   └── yolov8n.pt                  # YOLOv8 pre-trained model for object verification
├── database/                       # SQL scripts and relational documentation
│   ├── schema.sql                  # Canonical 3NF DDL schema
│   ├── seed.sql                    # Initial seed data
│   ├── procedures.sql              # Stored procedures
│   ├── triggers.sql                # Database triggers
│   ├── views.sql                   # Reporting views
│   └── indexes.sql                 # Index definitions
├── docs/                           # Architecture and ML handoff guides
│   └── ML_INTEGRATION_HANDOFF.md   # Model deployment and evaluation notes
├── frontend/                       # React 19 + Vite frontend
│   ├── src/
│   │   ├── components/             # Reusable UI widgets, badges, navbar, sidebar
│   │   ├── context/                # AuthContext and state management
│   │   ├── locales/                # Multi-language dictionary and voice helpers
│   │   ├── pages/                  # Dashboard, Livestock, Vitals, Register, etc.
│   │   ├── services/               # Axios API client and Dexie.js offline DB
│   │   ├── App.jsx                 # Routing and protected layout
│   │   └── main.jsx                # Application root entrypoint
│   ├── package.json                # Node.js dependencies and scripts
│   └── vite.config.js              # Vite configuration and PWA plugin setup
├── ml/                             # Machine learning models and training scripts
│   ├── saved_model/                # MobileNetV2 disease classifier artifact
│   ├── saved_model_v2/             # Improved MobileNetV2 disease classifier
│   ├── dataset.csv                 # 1,000-sample physiological vitals dataset
│   ├── model.pkl                   # Trained Random Forest vitals risk estimator
│   ├── predict.py                  # Standalone vitals inference service
│   ├── inference_service.py        # Microservice runner for image screening
│   ├── train_model.py              # Vision training pipeline
│   └── evaluate_external.py        # Evaluation pipeline for external image sets
├── .env.example                    # Environment configuration template
├── .gitignore                      # Git exclusion rules
├── startup.txt                     # Quick command startup cheat-sheet
└── README.md                       # Comprehensive platform documentation
```

---

## Database Architecture & 3NF Schema

The database follows **Third Normal Form (3NF)** standards with 16 core entities:

```mermaid
erDiagram
    users ||--o{ farms : "owns"
    users ||--o| veterinarians : "extends profile"
    users ||--o{ disease_history : "diagnosed by"
    users ||--o{ vaccinations : "administered by"
    users ||--o{ idempotency_records : "logs"

    farms ||--o{ livestock : "houses"

    livestock ||--o{ health_records : "vitals"
    livestock ||--o{ feeding_records : "nutrition"
    livestock ||--o{ sensor_readings : "telemetry"
    livestock ||--o{ disease_history : "clinical log"
    livestock ||--o{ vaccinations : "immunized in"
    livestock ||--o{ treatments : "prescribed"
    livestock ||--o{ ai_predictions : "evaluated for"
    livestock ||--o{ health_alerts : "triggers"

    diseases ||--o{ disease_history : "classified in"
    diseases ||--o{ treatments : "targeted by"
    vaccines ||--o{ vaccinations : "dosed in"
    medicines ||--o{ treatments : "dispensed in"

    veterinarians ||--o{ treatments : "administers"
    health_records ||--o{ ai_predictions : "source vitals"
    ai_predictions ||--o{ health_alerts : "triggers alert"
```

### Table Summary
1. `users`: System accounts across `ADMIN`, `FARMER`, and `VETERINARIAN`.
2. `farms`: Multi-tenant farm records linked to farmer owners (`farmer_id`).
3. `livestock`: Animal profiles (species, breed, gender, DOB, weight, status).
4. `veterinarians`: Extended credentials, license numbers, and specialization.
5. `health_records`: Daily physiological metrics (temperature, heart rate, intake).
6. `feeding_records`: Feed schedules, quantities, water intake, and nutritional notes.
7. `diseases`: Master medical catalog with severity classifications.
8. `disease_history`: Clinical diagnoses resolving M:N livestock-disease relations.
9. `vaccines`: Master immunization catalog and dose intervals.
10. `vaccinations`: Immunization tracking and upcoming dose dates.
11. `medicines`: Pharmaceutical catalog and medical types.
12. `treatments`: Prescriptions and active clinical regimens.
13. `sensor_readings`: IoT time-series telemetry (DS18B20, MPU6050, Load Cell).
14. `ai_predictions`: Machine learning inference outputs and risk classifications.
15. `health_alerts`: System notifications triggered by acute conditions.
16. `idempotency_records`: Client UUID sync cache preventing duplicate writes.

---

## Role-Based Access Control (RBAC)

The application implements granular authorization via JWT tokens:
- **`FARMER`**: Can register/manage own farms, livestock, health records, view alerts, run the vitals calculator, and upload images for AI screening. Tenant isolation prevents farmers from seeing another farmer's animals.
- **`VETERINARIAN`**: Access to cross-farm medical records, diagnostic logs, prescription management, and clinical treatment authoring.
- **`ADMIN`**: Global system oversight, audit capabilities, user role management, and database telemetry monitoring.

---

## Offline-First Architecture & Sync Engine

To support rural environments with spotty cellular coverage, SmartLivestock employs an **Offline-First Synchronization Engine**:
1. **Client Storage**: All read operations are cached locally via **IndexedDB** using **Dexie.js**.
2. **Mutation Queue**: Offline creates and updates (animals, health records) are queued in `syncQueue` with a unique `client_uuid`.
3. **Background Sync**: The application monitors network availability (`navigator.onLine`). When internet connectivity resumes, mutations are dispatched to `POST /api/sync/process-queue`.
4. **Idempotency Protection**: The backend logs transactions in `idempotency_records`. Re-sent mutations due to poor connections return the original response without creating duplicate database rows.

---

## AI & Machine Learning Subsystems

### 1. Vitals Calculator & Random Forest Risk Predictor
- **File**: `ml/predict.py` (served via `/api/predictions/estimate-risk`)
- **Model**: `RandomForestClassifier(max_depth=10, random_state=42)` stored in `ml/model.pkl`.
- **Inputs**:
  - Body Temperature (°C) — *Importance: 65.93%*
  - Daily Food Intake (kg) — *Importance: 10.26%*
  - Heart Rate (BPM) — *Importance: 6.07%*
  - Weight Change (kg) — *Importance: 4.04%*
  - Water Intake (L) — *Importance: 3.87%*
  - Age (Years) — *Importance: 3.65%*
  - Previous Disease Count — *Importance: 3.41%*
  - Activity Level (`LOW`, `NORMAL`, `HIGH`) — *Importance: 2.78%*
- **Mathematical Formulation**:
  Ensemble posterior probability across $T = 100$ trees:
  $$\hat{P}(c \mid \mathbf{x}) = \frac{1}{T} \sum_{t=1}^{T} P_t(y = c \mid \mathbf{x})$$
  $$\text{Risk Score} = \max_c \hat{P}(c \mid \mathbf{x}) \times 100\%$$
- **Condition Heuristic**: Maps predicted states (`LOW`, `MEDIUM`, `HIGH`) to actionable clinical explanations (e.g., *Febrile Illness / Mastitis*, *Severe Digestive Disorder / Anorexia*).

### 2. Image-Based Livestock Disease Screening
- **Files**: `backend/app/services/cow_image_service.py`, `ml/inference_service.py`
- **Supported Species**: Cow, Buffalo, Goat, Poultry.
- **Model Architecture**: MobileNetV2 Transfer Learning (`ml/saved_model_v2/cow_disease_classifier_v2.keras`) with YOLOv8 object verification (`yolov8n.pt`).
- **Target Conditions**:
  - Foot-and-Mouth Disease (FMD)
  - Lumpy Skin Disease (LSD)
  - Healthy Controls

---

## Multilingual Accessibility & Voice Narration

- **Languages Supported**: English (`en`), Hindi (`hi`), Marathi (`mr`).
- **Zero-Reload Switching**: Language selection updates the entire interface instantly without clearing form inputs.
- **Persistent Preferences**: Language and voice state are saved in `localStorage`.
- **Web Speech Narration**:
  - Uses `hi-IN` and `mr-IN` voice profiles via the browser's built-in `window.speechSynthesis`.
  - Includes interactive controls: Listen, Pause, Resume, Stop.
  - **Privacy Guarantee**: Only static form instructions and labels are spoken; passwords, personal details, and user inputs are strictly excluded from speech synthesis.
  - **Safe Fallback**: If regional voice packs are absent on the client machine, a friendly Devanagari message is shown rather than reading regional text using an English voice.

---

## Prerequisites & Environment Setup

- **Python**: Version `3.10` or `3.11` (Python 3.11 recommended for TensorFlow compatibility).
- **Node.js**: Version `18.x` or `20.x` LTS.
- **Database**:
  - *Option A (Default/Development)*: Zero configuration required; automatically uses SQLite (`smartlivestock.db`).
  - *Option B (Production)*: MySQL 8.0+ server running on `localhost:3306`.
- **Operating System**: Windows 10/11, Ubuntu 22.04+, or macOS.

---

## Installation & Setup Guide

### 1. Backend Setup

```bash
# Navigate to the backend directory
cd backend

# Create and activate a Python virtual environment
python -m venv .venv

# Windows activation
.venv\Scripts\activate
# Linux/macOS activation
# source .venv/bin/activate

# Install required dependencies
pip install -r requirements.txt

# Copy environment configuration
cp ../.env.example .env
```

### 2. Frontend Setup

```bash
# Navigate to the frontend directory
cd frontend

# Install Node dependencies
npm install

# Build production bundle (or run dev server)
npm run build
```

### 3. Machine Learning Microservice Setup

The backend will automatically evaluate the Random Forest model and invoke built-in runners. If running the high-performance ML inference microservice for image predictions:

```bash
# Start ML microservice on port 8001
python ml/inference_service.py --serve --port 8001
```

---

## Running the Entire Platform

### Step 1: Initialize Database & Seed Demo Records
```bash
# From project root
python backend/setup_db.py
```
*Creates all 16 tables in `smartlivestock.db` (or MySQL) and populates demo users and livestock.*

### Step 2: Start the FastAPI Backend
```bash
python -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000 --reload
```
*API will be available at: `http://localhost:8000`*  
*Swagger Documentation: `http://localhost:8000/docs`*

### Step 3: Start the React Frontend
```bash
cd frontend
npm run dev -- --port 5173
```
*Web application accessible at: `http://localhost:5173`*

### Pre-Configured Demo Credentials
| Role | Email | Password |
|---|---|---|
| **Admin** | `admin@smartlivestock.com` | `Password123!` |
| **Farmer** | `ramesh@greenvalley.com` | `Password123!` |
| **Veterinarian** | `dr.verma@livestockvet.org` | `Password123!` |

---

## REST API Documentation & Endpoints

| Category | Method | Endpoint | Description |
|---|---|---|---|
| **Auth** | `POST` | `/api/auth/register` | Register new user account |
| **Auth** | `POST` | `/api/auth/login` | Authenticate and obtain JWT token |
| **Auth** | `GET` | `/api/auth/me` | Fetch active user identity |
| **Farms** | `GET` / `POST` | `/api/farms` | List and create farm tenant records |
| **Livestock** | `GET` / `POST` | `/api/livestock` | Manage livestock registry |
| **Health** | `GET` / `POST` | `/api/health-records` | Daily vital sign logs |
| **Feeding** | `GET` / `POST` | `/api/feeding-records` | Feed and water intake records |
| **Diseases** | `GET` | `/api/diseases` | Catalog of recognized conditions |
| **Vaccines** | `GET` / `POST` | `/api/vaccines` | Vaccine catalog and scheduling |
| **Treatments** | `GET` / `POST` | `/api/treatments` | Veterinary prescriptions |
| **AI Vitals** | `POST` | `/api/predictions/estimate-risk` | Interactive Random Forest risk calculation |
| **AI Vision** | `POST` | `/api/predictions/image` | Computer vision screening endpoint |
| **Alerts** | `GET` | `/api/health-alerts` | High-risk alerts and warnings |
| **Dashboard** | `GET` | `/api/dashboard/stats` | Aggregated farm metrics |
| **Sync** | `POST` | `/api/sync/process-queue` | Offline mutation queue replay |

---

## Verified Model Performance Metrics

All metrics reported below are empirically verified from training and evaluation logs in `ml/saved_model/` and `ml/saved_model_v2/`:

### MobileNetV2 Image Disease Classifier (Model v1)
- **Architecture**: MobileNetV2 Transfer Learning with GlobalAveragePooling2D and Dropout (0.2).
- **Test Set Accuracy**: **91.38%**
- **Test Loss**: **0.2228**
- **Per-Class Metrics**:
  - *Foot-and-Mouth*: Precision: `94.29%`, Recall: `88.39%`, F1-Score: `91.24%` (Support: 112)
  - *Healthy*: Precision: `90.36%`, Recall: `91.75%`, F1-Score: `91.05%` (Support: 194)
  - *Lumpy Skin*: Precision: `90.81%`, Recall: `92.82%`, F1-Score: `91.80%` (Support: 181)

### MobileNetV2 Image Disease Classifier (Model v2)
- **Architecture**: Retrained MobileNetV2 on augmented data splits (`data_split_v2`).
- **Test Set Accuracy**: **88.74%**
- **Test Loss**: **0.2723**
- **Per-Class Metrics**:
  - *Foot-and-Mouth*: Precision: `86.78%`, Recall: `93.75%`, F1-Score: `90.13%` (Support: 112)
  - *Healthy*: Precision: `87.37%`, Recall: `88.27%`, F1-Score: `87.82%` (Support: 196)
  - *Lumpy Skin*: Precision: `90.86%`, Recall: `85.65%`, F1-Score: `88.18%` (Support: 209)

### Tabular Vitals Risk Estimator
- **Model**: `RandomForestClassifier(max_depth=10, random_state=42)`
- **Dataset**: 1,000 physiological observation samples (`ml/dataset.csv`).
- **Key Determinants**: Body temperature (65.93%) and food intake (10.26%).

---

## Testing Instructions

### 1. Backend Reliability & Tenant Isolation Tests
```bash
python backend/test_multi_tenant_isolation.py
python backend/test_offline_sync.py
python backend/test_poultry_registration.py
```

### 2. Frontend Linting & Production Build
```bash
cd frontend
# Run Oxlint
npm run lint

# Run Vite production bundle build
npm run build
```

---

## Limitations

1. **Non-Diagnostic AI Screening**: All machine learning outputs represent probabilistic risk estimates and screening indicators; they do not replace formal clinical diagnosis by a licensed veterinarian.
2. **Species Support**: Image-based screening currently supports Cows, Buffaloes, Goats, and Poultry. Sheep image classification is not yet supported.
3. **Voice TTS Availability**: Web Speech API audio output depends on language voices installed in the user's browser or operating system.

---

## Future Roadmap

- **IoT Telemetry Hardware**: Real-time integration with ESP32-based temperature and biometric sensor collars.
- **Edge Deployment**: Quantizing TensorFlow models into TFLite format to run on-device inference without internet access.
- **Automated Weather Risk Modeling**: Incorporating humidity and environmental temperature feeds for heat-stress forecasting.
- **Supply Chain & Market Integration**: Milk yield logging and market price optimization for dairy farmers.

---

## Academic Course Information

- **Project Title**: SmartLivestock DBMS
- **Course**: Database Management Systems (DBMS) Capstone Project
- **Domain**: Cloud Computing, Distributed Database Systems, Artificial Intelligence in Agriculture

---

## Contributors

- **Samarth** ([@GitHub-Username](https://github.com/)) — *Full-Stack Architecture, Database Design & AI Engineering*
- **Team Bit Wizards / CodeApex** — *Research, Dataset Cleaning & UI/UX Design*

---

*Licensed under the [MIT License](LICENSE).*
