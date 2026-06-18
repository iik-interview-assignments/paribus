import asyncio
import csv
import io
import logging
import os
import time
import uuid

logger = logging.getLogger(__name__)

import httpx
from fastapi import HTTPException

from schemas.hospital import BulkCreateResponse, HospitalResult

BASE_URL = os.getenv("BASE_URL", "https://hospital-directory.onrender.com")
TIMEOUT = 55.0
MAX_HOSPITALS = 20
MAX_RETRIES = 2


async def _post_hospital(client: httpx.AsyncClient, row: dict, batch_id: str) -> dict:
    payload = {
        "name": row["name"],
        "address": row["address"],
        "creation_batch_id": batch_id,
    }
    if row.get("phone"):
        payload["phone"] = row["phone"]

    for attempt in range(MAX_RETRIES + 1):
        try:
            response = await client.post(f"{BASE_URL}/hospitals/", json=payload, timeout=TIMEOUT)
            response.raise_for_status()
            return response.json()
        except Exception:
            if attempt == MAX_RETRIES:
                raise
            await asyncio.sleep(1)


def parse_csv(contents: bytes) -> list[dict]:
    text = contents.decode("utf-8")
    reader = csv.DictReader(io.StringIO(text))

    if not reader.fieldnames or "name" not in reader.fieldnames or "address" not in reader.fieldnames:
        raise HTTPException(
            status_code=400,
            detail="CSV must contain 'name' and 'address' columns. 'phone' is optional.",
        )

    rows = [row for row in reader if any(v.strip() for v in row.values())]

    if len(rows) == 0:
        raise HTTPException(status_code=400, detail="CSV contains no hospital entries.")

    if len(rows) > MAX_HOSPITALS:
        raise HTTPException(
            status_code=400,
            detail=f"CSV exceeds the maximum of {MAX_HOSPITALS} hospital entries.",
        )

    return rows


async def process_bulk_upload(contents: bytes) -> BulkCreateResponse:
    rows = parse_csv(contents)
    batch_id = str(uuid.uuid4())
    start_time = time.time()

    hospitals_result: list[HospitalResult] = []
    processed = 0
    failed = 0

    async with httpx.AsyncClient() as client:
        tasks = [_post_hospital(client, row, batch_id) for row in rows]
        results = await asyncio.gather(*tasks, return_exceptions=True)

        for i, (row, result) in enumerate(zip(rows, results)):
            if isinstance(result, Exception):
                failed += 1
                hospitals_result.append(HospitalResult(
                    row=i + 1,
                    hospital_id=None,
                    name=row.get("name", ""),
                    status="failed",
                ))
            else:
                processed += 1
                hospitals_result.append(HospitalResult(
                    row=i + 1,
                    hospital_id=result.get("id"),
                    name=row.get("name", ""),
                    status="created",
                ))

        batch_activated = False
        if processed > 0:
            try:
                activate_resp = await client.patch(
                    f"{BASE_URL}/hospitals/batch/{batch_id}/activate",
                    timeout=TIMEOUT,
                )
                activate_resp.raise_for_status()
                batch_activated = True
                for h in hospitals_result:
                    if h.status == "created":
                        h.status = "created_and_activated"
            except Exception:
                pass

    total = len(rows)
    if failed == 0:
        logger.info(f"Batch {batch_id}: SUCCESS — {processed}/{total} hospitals processed.")
    else:
        logger.warning(f"Batch {batch_id}: PARTIAL — {processed}/{total} processed, {failed}/{total} failed.")

    return BulkCreateResponse(
        batch_id=batch_id,
        total_hospitals=len(rows),
        processed_hospitals=processed,
        failed_hospitals=failed,
        processing_time_seconds=round(time.time() - start_time, 2),
        batch_activated=batch_activated,
        hospitals=hospitals_result,
    )
