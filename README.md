# NeoWatch — Neonatal Hypoxia Dashboard
## Raspberry Pi 5 Deployment Guide

---

## Overview

NeoWatch is a Django-based real-time NICU monitoring dashboard featuring:
- **Linked List** data structure for dynamic baby management
- **Stack** for danger tracking (push prediction levels 0/1/2)
- **Random Forest** ML model for hypoxia risk prediction
- **Chart.js** interactive vital sign graphs
- **Auto Excel logging** of every vitals submission
- **Critical popup alerts** when stack top == 2

---

## Project Structure

```
neonatal_dashboard/
├── manage.py
├── settings.py
├── urls.py
├── requirements.txt
├── neonatal.db               # SQLite database (auto-created)
├── excel_logs/
│   └── vitals_log.xlsx       # Auto-generated on first submission
├── ml_model/
│   ├── predictor.py          # Random Forest model
│   └── hypoxia_rf_model.pkl  # Trained model (auto-generated)
└── neonatal_app/
    ├── models.py             # Django ORM models
    ├── views.py              # Page views + REST API
    ├── data_structures.py    # Linked List + Stack implementations
    ├── excel_logger.py       # Auto Excel logging
    ├── admin.py
    └── templates/
        └── neonatal_app/
            ├── base.html
            ├── dashboard.html    # Main baby grid
            └── baby_detail.html  # Individual baby + charts
```

---

## Installation on Raspberry Pi 5

### 1. System Setup
```bash
sudo apt update && sudo apt upgrade -y
sudo apt install python3-pip python3-venv git -y
```

### 2. Clone / Copy Project
```bash
cd ~
# Copy project files here
cd neonatal_dashboard
```

### 3. Create Virtual Environment
```bash
python3 -m venv venv
source venv/bin/activate
```

### 4. Install Dependencies
```bash
pip install -r requirements.txt
```

> **Note:** scikit-learn may take a few minutes to install on Raspberry Pi.
> If it fails, the system falls back to a rule-based predictor automatically.

### 5. Initialize Database
```bash
python manage.py makemigrations neonatal_app
python manage.py migrate
python manage.py createsuperuser  # optional, for /admin
```

### 6. Train ML Model (first run)
```bash
python -c "import sys; sys.path.insert(0,'ml_model'); from predictor import train_and_save_model; train_and_save_model()"
```

### 7. Run Development Server
```bash
python manage.py runserver 0.0.0.0:8000
```
Access at: `http://<pi-ip>:8000`

---

## Production Deployment (Gunicorn + Systemd)

### Install Gunicorn
```bash
pip install gunicorn
```

### Create Systemd Service
```bash
sudo nano /etc/systemd/system/neowatch.service
```

Paste:
```ini
[Unit]
Description=NeoWatch Neonatal Dashboard
After=network.target

[Service]
User=pi
WorkingDirectory=/home/pi/neonatal_dashboard
Environment="DJANGO_SETTINGS_MODULE=settings"
ExecStart=/home/pi/neonatal_dashboard/venv/bin/gunicorn \
    --workers 2 \
    --bind 0.0.0.0:8000 \
    --timeout 120 \
    neonatal_dashboard.wsgi:application
Restart=always

[Install]
WantedBy=multi-user.target
```

### Enable & Start
```bash
sudo systemctl daemon-reload
sudo systemctl enable neowatch
sudo systemctl start neowatch
sudo systemctl status neowatch
```

---

## API Reference

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/` | Main dashboard (all baby cards) |
| GET | `/baby/<id>/` | Baby detail page with vitals + graphs |
| POST | `/api/vitals/submit/` | Submit vitals → ML predict → Excel log |
| GET | `/api/vitals/<id>/history/` | Vitals history for charts |
| GET | `/api/babies/status/` | All baby status summary (polling) |
| POST | `/api/babies/add/` | Register new baby |
| GET | `/api/alerts/<id>/stack/` | Alert stack for baby |
| POST | `/api/alerts/<id>/acknowledge/` | Clear critical alerts |

### Submit Vitals Example
```bash
curl -X POST http://localhost:8000/api/vitals/submit/ \
  -H "Content-Type: application/json" \
  -d '{
    "baby_id": 1,
    "spo2": 88.5,
    "heart_rate": 185,
    "temperature": 38.9,
    "pf_index": 160
  }'
```

Response:
```json
{
  "status": "ok",
  "prediction_level": 2,
  "confidence": {"0": 2.1, "1": 8.4, "2": 89.5},
  "is_critical": true,
  "timestamp": "2025-01-15T14:32:01.123456"
}
```

---

## Data Structures

### Linked List (BabyLinkedList)
- Dynamically manages baby nodes
- O(1) insertion at head
- O(1) lookup via internal index dict
- Each node holds: `vitals_history`, `alert_stack`, baby metadata

### Stack (AlertStack)
- **ONLY used for danger tracking**
- push(level, message, timestamp) — adds prediction result to top
- peek() — returns top level without removing
- is_critical() — returns True when top == 2 → triggers popup alert

### Prediction Levels
| Level | Label | SpO₂ | HR | Temp | P/F |
|-------|-------|------|----|------|-----|
| 0 | Normal | ≥95% | 120–160 | 36.5–37.5°C | ≥300 |
| 1 | Warning | 90–95% | 160–180 | 37.5–38.5°C | 200–300 |
| 2 | Critical | <90% | >180 or <100 | >38.5°C or <36°C | <200 |

---

## Excel Log Format

File: `excel_logs/vitals_log.xlsx`

Columns: Timestamp, Patient ID, Baby Name, SpO₂, Heart Rate, Temperature, PF Index, Prediction Level, Prediction Label, Confidence Normal (%), Confidence Warning (%), Confidence Critical (%)

Rows are color-coded: 🟢 Normal, 🟡 Warning, 🔴 Critical

---

## Network Sensor Integration (Optional)

To push vitals from a sensor/microcontroller on the same network:

```python
import requests

vitals = {
    "baby_id": 1,
    "spo2": 94.5,
    "heart_rate": 148,
    "temperature": 37.1,
    "pf_index": 310
}
r = requests.post("http://<pi-ip>:8000/api/vitals/submit/", json=vitals)
print(r.json())
```
