# Hospital Bulk Processing System

A FastAPI service that accepts CSV uploads and bulk-creates hospital records via the Hospital Directory API. Assignment by Asad.

---

## Project Overview

This system exposes a single endpoint — `POST /hospitals/bulk` — that:

1. Accepts a `.csv` file containing hospital records
2. Generates a unique batch ID (UUID) for the upload
3. Concurrently POSTs each hospital to the external Hospital Directory API
4. Activates the batch once all records are processed
5. Returns a full processing summary with per-hospital status

Failed individual hospital entries are retried up to **2 times** before being marked as failed. The batch activation still proceeds if at least one hospital was created successfully.

---

## Project Structure

```
.
├── main.py                  # FastAPI app entry point
├── run.py                   # Starts the uvicorn server
├── requirements.txt
├── routers/
│   └── hospitals.py         # Route definitions with Swagger docs
├── services/
│   └── hospital_service.py  # CSV parsing and bulk processing logic
└── schemas/
    └── hospital.py          # Pydantic request/response models
```

---

## Getting Started

### 1. Install dependencies

**Option A — system-wide:**
```bash
pip install -r requirements.txt --break-system-packages
```

**Option B — virtual environment:**
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### 2. Configure environment

The `.env` file at the project root controls the external API base URL:

```env
BASE_URL=https://hospital-directory.onrender.com
```

Change `BASE_URL` to point to a different Hospital Directory API instance if needed.

### 3. Start the server

```bash
python run.py
```

The API will be available at `http://localhost:8000`.

### 3. View interactive docs

Open `http://localhost:8000/docs` in your browser for the full Swagger UI.

---

## Endpoint

### `POST /hospitals/bulk`

Upload a CSV file to bulk-create and activate hospital records.

**Request:** `multipart/form-data` with a `file` field containing a `.csv` file.

**CSV Format:**

```
name,address,phone
General Hospital,123 Main St,555-1234
City Clinic,456 Oak Ave,
Rural Health Center,789 Pine Rd,555-5678
```

| Column    | Required | Description          |
|-----------|----------|----------------------|
| `name`    | Yes      | Hospital name        |
| `address` | Yes      | Full address         |
| `phone`   | No       | Contact phone number |

**Restrictions:**
- Maximum 20 hospitals per upload
- File must have a `.csv` extension
- `name` and `address` columns are mandatory

**Example response:**

```json
{
  "batch_id": "550e8400-e29b-41d4-a716-446655440000",
  "total_hospitals": 3,
  "processed_hospitals": 3,
  "failed_hospitals": 0,
  "processing_time_seconds": 4.21,
  "batch_activated": true,
  "hospitals": [
    { "row": 1, "hospital_id": 101, "name": "General Hospital", "status": "created_and_activated" },
    { "row": 2, "hospital_id": 102, "name": "City Clinic", "status": "created_and_activated" },
    { "row": 3, "hospital_id": 103, "name": "Rural Health Center", "status": "created_and_activated" }
  ]
}
```
