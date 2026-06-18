from fastapi import APIRouter, File, HTTPException, UploadFile

from schemas.hospital import BulkCreateResponse
from services.hospital_service import process_bulk_upload

router = APIRouter(prefix="/hospitals", tags=["Hospitals"])


@router.post(
    "/bulk",
    response_model=BulkCreateResponse,
    summary="Bulk create hospitals from CSV",
    description="""
> **Note:** The first request may take approximately 30 seconds or more due to the external Hospital Directory API server cold start. Subsequent requests are generally faster and complete well under 30 seconds.

Upload a CSV file to create multiple hospital records in bulk.

---

### CSV Format

The file must be a valid `.csv` with the following columns:

| Column    | Required | Description              |
|-----------|----------|--------------------------|
| `name`    | Yes      | Hospital name            |
| `address` | Yes      | Full address             |
| `phone`   | No       | Contact phone number     |

**Example CSV:**
```
name,address,phone
General Hospital,123 Main St,555-1234
City Clinic,456 Oak Ave,
Rural Health Center,789 Pine Rd,555-5678
```

---

### Restrictions

- Maximum **20 hospitals** per upload.
- File must be a `.csv` — no other formats accepted.
- Rows with all empty values are ignored.
- Each hospital POST to the external API is retried up to **2 times** on failure with a **55-second timeout**.

---

### Processing Workflow

1. CSV is validated (headers and row count).
2. A unique **batch ID** (UUID) is generated for the upload.
3. Each hospital is POSTed to the Hospital Directory API concurrently with the batch ID.
4. Once all rows are processed, the batch is **activated** via `PATCH /hospitals/batch/{batch_id}/activate`.
5. Results are returned with per-hospital status.

---

### Response

| Field                    | Description                                         |
|--------------------------|-----------------------------------------------------|
| `batch_id`               | UUID assigned to this upload                        |
| `total_hospitals`        | Total rows in the CSV                               |
| `processed_hospitals`    | Successfully created hospitals                      |
| `failed_hospitals`       | Hospitals that failed after retries                 |
| `processing_time_seconds`| Total time taken                                    |
| `batch_activated`        | Whether batch activation succeeded                  |
| `hospitals`              | Per-hospital result list                            |

Each entry in `hospitals`:

| Field         | Description                                              |
|---------------|----------------------------------------------------------|
| `row`         | Row number in the CSV (1-indexed)                        |
| `hospital_id` | ID assigned by the external API (`null` if failed)       |
| `name`        | Hospital name from CSV                                   |
| `status`      | `created_and_activated`, `created`, or `failed`          |


 : TXTVIEWS @ https://txtviews.com
""",
    responses={
        400: {"description": "Invalid CSV format, missing required columns, or too many entries."},
        200: {"description": "Bulk processing completed. Check `failed_hospitals` for partial failures."},
    },
)
async def bulk_create_hospitals(file: UploadFile = File(..., description="CSV file with columns: name, address, phone (optional)")):
    if not file.filename.endswith(".csv"):
        raise HTTPException(status_code=400, detail="Uploaded file must have a .csv extension.")

    contents = await file.read()
    return await process_bulk_upload(contents)
