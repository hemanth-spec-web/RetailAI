"""
POS CSV Ingestion and Data Quality Validation Engine.
Provides row-level validation, duplicate detection, unknown SKU checking,
dry-run preview mode, and atomic transactional database writes.
"""

import csv
import io
from datetime import datetime, timezone
from typing import List, Dict, Any, Optional, Tuple, Set
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
import logging
import uuid

from app.models.models import (
    Store, Product, POSDataImport, POSDataQualityIssue, POSTransaction
)
from app.pos.base import (
    NormalizedPOSTransaction,
    NormalizedPOSItem,
    POSDataQualityError,
    POSImportResult
)
from app.pos.normalizer import normalize_and_persist_pos_transaction

logger = logging.getLogger(__name__)

REQUIRED_COLUMNS = {"transaction_id", "timestamp", "sku", "quantity", "unit_price"}

# Column aliases to support flexible CSV schemas
COLUMN_ALIASES = {
    "transaction_id": ["transaction_id", "tx_id", "id", "receipt_id", "receipt_number", "order_id"],
    "timestamp": ["timestamp", "datetime", "date_time", "created_at", "time", "date"],
    "sku": ["sku", "product_id", "item_id", "barcode", "upc", "code"],
    "product_name": ["product_name", "name", "item_name", "description", "product"],
    "category": ["category", "dept", "department", "category_name"],
    "quantity": ["quantity", "qty", "units", "count"],
    "unit_price": ["unit_price", "price", "retail_price", "selling_price"],
    "discount": ["discount", "discount_amount", "promo_discount"],
    "tax": ["tax", "tax_amount", "vat"],
    "total": ["total", "total_price", "net_amount", "line_total"],
    "cost": ["cost", "cost_price", "unit_cost", "cogs"],
    "cashier_id": ["cashier_id", "cashier", "operator_id", "cashier_name"],
    "counter_number": ["counter_number", "counter", "register", "terminal", "lane"],
    "payment_method": ["payment_method", "tender_type", "payment_type", "tender"]
}


def _map_header_row(headers: List[str]) -> Dict[str, str]:
    """Maps header columns to normalized internal field names."""
    normalized_headers = [h.strip().lower().replace(" ", "_").replace("-", "_") for h in headers]
    field_map = {}
    for canon_name, aliases in COLUMN_ALIASES.items():
        for i, header in enumerate(normalized_headers):
            if header in aliases:
                field_map[canon_name] = headers[i]
                break
    return field_map


def _parse_timestamp(val: str) -> Optional[datetime]:
    if not val:
        return None
    val_clean = val.strip()
    formats = [
        "%Y-%m-%dT%H:%M:%S%z",
        "%Y-%m-%dT%H:%M:%SZ",
        "%Y-%m-%d %H:%M:%S",
        "%Y-%m-%d %H:%M:%S%z",
        "%Y-%m-%dT%H:%M:%S",
        "%Y-%m-%d",
        "%m/%d/%Y %H:%M:%S",
        "%m/%d/%Y %H:%M",
        "%d/%m/%Y %H:%M:%S",
        "%d/%m/%Y %H:%M"
    ]
    for fmt in formats:
        try:
            dt = datetime.strptime(val_clean, fmt)
            if dt.tzinfo is None:
                dt = dt.replace(tzinfo=timezone.utc)
            return dt
        except ValueError:
            continue
    try:
        # Fallback to ISO format with Z replacement
        dt = datetime.fromisoformat(val_clean.replace("Z", "+00:00"))
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt
    except Exception:
        return None


async def import_pos_csv(
    csv_content: str,
    store_id: str,
    db: AsyncSession,
    filename: str = "pos_import.csv",
    dry_run: bool = False,
    is_demo: bool = False
) -> POSImportResult:
    """
    Parses and validates CSV transaction records, executes quality checks,
    detects duplicates and unknown SKUs, and atomically persists if not dry_run.
    """
    import_id = str(uuid.uuid4())
    issues: List[POSDataQualityError] = []
    warnings: List[str] = []

    # 1. Parse CSV structure
    try:
        reader = csv.reader(io.StringIO(csv_content.strip()))
        rows = list(reader)
    except Exception as e:
        return POSImportResult(
            import_id=import_id,
            status="failed",
            dry_run=dry_run,
            warnings=[f"Failed to parse CSV file: {str(e)}"],
            issues=[
                POSDataQualityError(
                    row_number=None,
                    transaction_id="",
                    sku="",
                    issue_type="invalid_file_format",
                    severity="critical",
                    description=f"CSV file structure is invalid: {str(e)}"
                )
            ]
        )

    if not rows or len(rows) < 2:
        return POSImportResult(
            import_id=import_id,
            status="failed",
            dry_run=dry_run,
            warnings=["CSV file is empty or missing data rows."],
            issues=[
                POSDataQualityError(
                    row_number=1,
                    transaction_id="",
                    sku="",
                    issue_type="empty_file",
                    severity="critical",
                    description="CSV file contains no records."
                )
            ]
        )

    header_row = rows[0]
    field_map = _map_header_row(header_row)

    # Validate required columns
    missing_cols = []
    for req in ["transaction_id", "timestamp", "sku", "quantity", "unit_price"]:
        if req not in field_map:
            missing_cols.append(req)

    if missing_cols:
        return POSImportResult(
            import_id=import_id,
            status="failed",
            dry_run=dry_run,
            warnings=[f"CSV missing mandatory column(s): {', '.join(missing_cols)}"],
            issues=[
                POSDataQualityError(
                    row_number=1,
                    transaction_id="",
                    sku="",
                    issue_type="missing_required_columns",
                    severity="critical",
                    description=f"Missing required columns: {', '.join(missing_cols)}"
                )
            ]
        )

    # Get header indexes
    col_idx = {field: header_row.index(orig_col) for field, orig_col in field_map.items()}

    # Fetch existing SKUs for unknown SKU check
    prod_stmt = select(Product.sku).where(Product.store_id == store_id)
    prod_res = await db.execute(prod_stmt)
    known_skus: Set[str] = set(prod_res.scalars().all())

    # Fetch existing transaction IDs for duplicate check
    tx_stmt = select(POSTransaction.external_transaction_id).where(POSTransaction.store_id == store_id)
    tx_res = await db.execute(tx_stmt)
    existing_tx_ids: Set[str] = set(tx_res.scalars().all())

    # Parse and group line items by transaction_id
    tx_groups: Dict[str, Dict[str, Any]] = {}
    seen_in_batch_txs: Set[str] = set()
    records_received = 0
    records_rejected = 0
    unknown_products_count = 0
    duplicates_count = 0
    seen_unknown_skus_in_batch: Set[str] = set()

    for row_idx, row in enumerate(rows[1:], start=2):
        if not row or all(not str(cell).strip() for cell in row):
            continue  # Skip blank lines

        records_received += 1
        row_has_error = False

        # Extract values safely
        def get_val(key: str, default: str = "") -> str:
            if key in col_idx and col_idx[key] < len(row):
                return row[col_idx[key]].strip()
            return default

        raw_tx_id = get_val("transaction_id")
        raw_time = get_val("timestamp")
        raw_sku = get_val("sku")
        raw_qty = get_val("quantity", "1")
        raw_price = get_val("unit_price", "0.0")
        raw_name = get_val("product_name", f"Product {raw_sku}")
        raw_cat = get_val("category", "General")
        raw_discount = get_val("discount", "0.0")
        raw_tax = get_val("tax", "0.0")
        raw_cost = get_val("cost", "0.0")
        raw_cashier = get_val("cashier_id", "Staff A")
        raw_counter = get_val("counter_number", "1")
        raw_tender = get_val("payment_method", "credit_card")

        # 1. Check required values present
        if not raw_tx_id:
            issues.append(POSDataQualityError(
                row_number=row_idx,
                transaction_id="",
                sku=raw_sku,
                issue_type="missing_required_field",
                severity="critical",
                description=f"Row {row_idx}: Missing required transaction_id",
                raw_data={"row": row}
            ))
            row_has_error = True

        if not raw_sku:
            issues.append(POSDataQualityError(
                row_number=row_idx,
                transaction_id=raw_tx_id,
                sku="",
                issue_type="missing_required_field",
                severity="critical",
                description=f"Row {row_idx}: Missing required sku",
                raw_data={"row": row}
            ))
            row_has_error = True

        # 2. Parse Timestamp
        dt = _parse_timestamp(raw_time)
        if not dt:
            issues.append(POSDataQualityError(
                row_number=row_idx,
                transaction_id=raw_tx_id,
                sku=raw_sku,
                issue_type="invalid_timestamp",
                severity="critical",
                description=f"Row {row_idx}: Invalid timestamp format '{raw_time}'",
                raw_data={"row": row}
            ))
            row_has_error = True

        # 3. Parse Numbers
        try:
            qty = int(float(raw_qty))
            if qty <= 0:
                issues.append(POSDataQualityError(
                    row_number=row_idx,
                    transaction_id=raw_tx_id,
                    sku=raw_sku,
                    issue_type="invalid_numeric",
                    severity="critical",
                    description=f"Row {row_idx}: Quantity must be greater than 0 (got '{raw_qty}')",
                    raw_data={"row": row}
                ))
                row_has_error = True
        except ValueError:
            issues.append(POSDataQualityError(
                row_number=row_idx,
                transaction_id=raw_tx_id,
                sku=raw_sku,
                issue_type="invalid_numeric",
                severity="critical",
                description=f"Row {row_idx}: Invalid quantity value '{raw_qty}'",
                raw_data={"row": row}
            ))
            row_has_error = True
            qty = 1

        try:
            unit_price = float(raw_price)
            if unit_price < 0:
                issues.append(POSDataQualityError(
                    row_number=row_idx,
                    transaction_id=raw_tx_id,
                    sku=raw_sku,
                    issue_type="invalid_numeric",
                    severity="critical",
                    description=f"Row {row_idx}: Unit price cannot be negative (got '{raw_price}')",
                    raw_data={"row": row}
                ))
                row_has_error = True
        except ValueError:
            issues.append(POSDataQualityError(
                row_number=row_idx,
                transaction_id=raw_tx_id,
                sku=raw_sku,
                issue_type="invalid_numeric",
                severity="critical",
                description=f"Row {row_idx}: Invalid unit_price value '{raw_price}'",
                raw_data={"row": row}
            ))
            row_has_error = True
            unit_price = 0.0

        try:
            discount = float(raw_discount) if raw_discount else 0.0
            tax = float(raw_tax) if raw_tax else 0.0
            cost = float(raw_cost) if raw_cost else (unit_price * 0.65)
            counter_no = int(float(raw_counter)) if raw_counter else 1
        except ValueError:
            discount, tax, cost, counter_no = 0.0, 0.0, unit_price * 0.65, 1

        if row_has_error:
            records_rejected += 1
            continue

        # 4. Unknown SKU Warning
        if raw_sku not in known_skus and raw_sku not in seen_unknown_skus_in_batch:
            unknown_products_count += 1
            seen_unknown_skus_in_batch.add(raw_sku)
            issues.append(POSDataQualityError(
                row_number=row_idx,
                transaction_id=raw_tx_id,
                sku=raw_sku,
                issue_type="unknown_sku",
                severity="warning",
                description=f"Row {row_idx}: SKU '{raw_sku}' not found in store catalog; will auto-map.",
                raw_data={"sku": raw_sku, "name": raw_name, "category": raw_cat}
            ))

        # 5. Duplicate Check against existing DB
        if raw_tx_id in existing_tx_ids:
            if raw_tx_id not in seen_in_batch_txs:
                duplicates_count += 1
                seen_in_batch_txs.add(raw_tx_id)
                issues.append(POSDataQualityError(
                    row_number=row_idx,
                    transaction_id=raw_tx_id,
                    sku=raw_sku,
                    issue_type="duplicate_transaction",
                    severity="warning",
                    description=f"Row {row_idx}: Transaction ID '{raw_tx_id}' already exists in database. Idempotency applied.",
                    raw_data={"transaction_id": raw_tx_id}
                ))

        # Build line item
        line_total = (unit_price * qty) - discount + tax
        item_obj = NormalizedPOSItem(
            sku=raw_sku,
            product_name=raw_name,
            category=raw_cat,
            quantity=qty,
            unit_price=unit_price,
            cost_price=cost,
            discount=discount,
            tax=tax,
            total_price=line_total,
            raw_data={"row_number": row_idx}
        )

        if raw_tx_id not in tx_groups:
            tx_groups[raw_tx_id] = {
                "transaction_id": raw_tx_id,
                "timestamp": dt,
                "cashier_name": raw_cashier,
                "counter_number": counter_no,
                "payment_method": raw_tender,
                "items": [item_obj]
            }
        else:
            tx_groups[raw_tx_id]["items"].append(item_obj)

    records_valid = records_received - records_rejected

    # Aggregate metrics
    total_sales = 0.0
    total_units = 0
    date_min: Optional[datetime] = None
    date_max: Optional[datetime] = None

    normalized_tx_list: List[NormalizedPOSTransaction] = []

    for tx_id, group in tx_groups.items():
        # Check if entire transaction is a known duplicate
        items = group["items"]
        gross = sum(i.unit_price * i.quantity for i in items)
        disc = sum(i.discount for i in items)
        tax_sum = sum(i.tax for i in items)
        cost_sum = sum(i.cost_price * i.quantity for i in items)
        net = gross - disc + tax_sum
        tx_time = group["timestamp"]

        total_sales += net
        total_units += sum(i.quantity for i in items)

        if date_min is None or tx_time < date_min:
            date_min = tx_time
        if date_max is None or tx_time > date_max:
            date_max = tx_time

        normalized_tx_list.append(NormalizedPOSTransaction(
            external_transaction_id=tx_id,
            receipt_number=tx_id,
            timestamp=tx_time,
            store_id=store_id,
            items=items,
            gross_amount=gross,
            discount_amount=disc,
            tax_amount=tax_sum,
            net_amount=net,
            cost_amount=cost_sum,
            cashier_name=group["cashier_name"],
            counter_number=group["counter_number"],
            payment_method=group["payment_method"],
            status="completed",
            is_demo=is_demo,
            source="csv_import" if not is_demo else "demo_seed"
        ))

    if duplicates_count > 0:
        warnings.append(f"{duplicates_count} duplicate transaction(s) detected and safely de-duplicated.")
    if unknown_products_count > 0:
        warnings.append(f"{unknown_products_count} unknown SKU(s) detected and mapped.")
    if records_rejected > 0:
        warnings.append(f"{records_rejected} invalid row(s) rejected due to formatting or numerical errors.")

    # 6. Database Persistence (Transactional)
    if not dry_run and records_valid > 0:
        try:
            # Create import record
            import_record = POSDataImport(
                id=import_id,
                store_id=store_id,
                import_type="csv",
                filename=filename,
                status="completed" if records_rejected == 0 else "partial",
                dry_run=False,
                records_received=records_received,
                records_valid=records_valid,
                records_rejected=records_rejected,
                duplicates_count=duplicates_count,
                unknown_products_count=unknown_products_count,
                total_sales_amount=round(total_sales, 2),
                total_units_count=total_units,
                date_range_start=date_min,
                date_range_end=date_max,
                summary_json={
                    "total_transactions": len(normalized_tx_list),
                    "warnings": warnings
                },
                is_demo=is_demo
            )
            db.add(import_record)

            # Record quality issues
            for issue in issues:
                db_issue = POSDataQualityIssue(
                    id=str(uuid.uuid4()),
                    import_id=import_id,
                    store_id=store_id,
                    row_number=issue.row_number,
                    transaction_id_raw=issue.transaction_id,
                    sku_raw=issue.sku,
                    issue_type=issue.issue_type,
                    severity=issue.severity,
                    description=issue.description,
                    raw_data_json=issue.raw_data
                )
                db.add(db_issue)

            # Persist and normalize transactions
            for tx in normalized_tx_list:
                await normalize_and_persist_pos_transaction(
                    tx=tx,
                    db=db,
                    pos_connection_id=None,
                    is_demo=is_demo
                )

            await db.commit()
            logger.info(f"Successfully committed POS CSV import {import_id}: {records_valid} records, {len(normalized_tx_list)} transactions")
        except Exception as e:
            await db.rollback()
            logger.error(f"Transaction failed during POS CSV import: {e}")
            return POSImportResult(
                import_id=import_id,
                status="failed",
                dry_run=dry_run,
                warnings=[f"Database transaction error: {str(e)}"],
                issues=[
                    POSDataQualityError(
                        row_number=None,
                        transaction_id="",
                        sku="",
                        issue_type="database_error",
                        severity="critical",
                        description=f"Transaction rolled back: {str(e)}"
                    )
                ]
            )

    return POSImportResult(
        import_id=import_id,
        status="completed" if (records_rejected == 0 and not dry_run) else ("validating" if dry_run else "partial"),
        dry_run=dry_run,
        records_received=records_received,
        records_valid=records_valid,
        records_rejected=records_rejected,
        duplicates=duplicates_count,
        unknown_products=unknown_products_count,
        total_sales=round(total_sales, 2),
        total_units=total_units,
        date_range_start=date_min,
        date_range_end=date_max,
        warnings=warnings,
        issues=issues
    )
