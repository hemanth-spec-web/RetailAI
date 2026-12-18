"""
POS Transaction Normalization Service.
Maps normalized POS transactions into Retail AI's Sale, SaleItem, and Product entities.
Guarantees strict idempotency and preserves existing sales records.
"""

from datetime import datetime, timezone
from typing import Dict, Any, Optional, Tuple, List
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
import logging
import uuid

from app.models.models import (
    Store, Product, Category, Sale, SaleItem,
    POSTransaction, POSTransactionItem, POSProductMapping
)
from app.pos.base import NormalizedPOSTransaction, NormalizedPOSItem

logger = logging.getLogger(__name__)


async def get_or_create_product(
    store_id: str,
    sku: str,
    product_name: str,
    category_name: str,
    unit_price: float,
    cost_price: float,
    db: AsyncSession
) -> Product:
    """
    Finds existing product by store and SKU. If missing, finds or creates Category and Product.
    """
    stmt = select(Product).where(Product.store_id == store_id, Product.sku == sku)
    res = await db.execute(stmt)
    existing_product = res.scalar_one_or_none()
    if existing_product:
        return existing_product

    # Check mapping
    map_stmt = select(POSProductMapping).where(
        POSProductMapping.store_id == store_id,
        POSProductMapping.external_sku == sku
    )
    map_res = await db.execute(map_stmt)
    mapping = map_res.scalar_one_or_none()
    if mapping:
        p_res = await db.execute(select(Product).where(Product.id == mapping.product_id))
        mapped_prod = p_res.scalar_one_or_none()
        if mapped_prod:
            return mapped_prod

    # Find or create Category
    cat_name = category_name.strip() if category_name else "General Merchandise"
    cat_stmt = select(Category).where(Category.store_id == store_id, Category.name == cat_name)
    cat_res = await db.execute(cat_stmt)
    category = cat_res.scalar_one_or_none()
    if not category:
        category = Category(
            id=str(uuid.uuid4()),
            store_id=store_id,
            name=cat_name,
            description=f"Auto-created from POS import category '{cat_name}'"
        )
        db.add(category)
        await db.flush()

    new_product = Product(
        id=str(uuid.uuid4()),
        store_id=store_id,
        category_id=category.id,
        sku=sku,
        barcode=sku,
        name=product_name or f"Product {sku}",
        cost_price=cost_price if cost_price > 0 else round(unit_price * 0.65, 2),
        selling_price=unit_price if unit_price > 0 else 1.0,
        min_stock_threshold=10,
        max_stock_level=100,
        lead_time_days=2,
        location_zone="Main Sales Floor"
    )
    db.add(new_product)
    await db.flush()

    # Record mapping
    new_mapping = POSProductMapping(
        id=str(uuid.uuid4()),
        store_id=store_id,
        external_sku=sku,
        external_name=product_name,
        product_id=new_product.id,
        auto_created=True
    )
    db.add(new_mapping)
    await db.flush()

    return new_product


async def normalize_and_persist_pos_transaction(
    tx: NormalizedPOSTransaction,
    db: AsyncSession,
    pos_connection_id: Optional[str] = None,
    is_demo: bool = False
) -> Tuple[POSTransaction, Sale, bool]:
    """
    Normalizes a POSTransaction into POSTransaction + Sale + SaleItems.
    Returns (pos_tx, sale, is_new).
    If transaction with external_transaction_id exists for this store, returns existing without duplication.
    """
    # 1. Check idempotency on POSTransaction
    existing_pos_stmt = select(POSTransaction).where(
        POSTransaction.store_id == tx.store_id,
        POSTransaction.external_transaction_id == tx.external_transaction_id
    )
    res_pos = await db.execute(existing_pos_stmt)
    existing_pos = res_pos.scalar_one_or_none()

    if existing_pos:
        # Retrieve associated sale if any
        res_sale = await db.execute(select(Sale).where(Sale.id == existing_pos.sale_id))
        existing_sale = res_sale.scalar_one_or_none()
        return existing_pos, existing_sale, False

    # 2. Check idempotency on Sale by external_transaction_id
    existing_sale_stmt = select(Sale).where(
        Sale.store_id == tx.store_id,
        Sale.external_transaction_id == tx.external_transaction_id
    )
    res_sale = await db.execute(existing_sale_stmt)
    existing_sale = res_sale.scalar_one_or_none()

    sale_id = existing_sale.id if existing_sale else str(uuid.uuid4())
    pos_tx_id = str(uuid.uuid4())

    # Create POSTransaction
    pos_tx = POSTransaction(
        id=pos_tx_id,
        store_id=tx.store_id,
        pos_connection_id=pos_connection_id,
        sale_id=sale_id,
        external_transaction_id=tx.external_transaction_id,
        receipt_number=tx.receipt_number,
        transaction_time=tx.timestamp,
        cashier_id=tx.cashier_id,
        cashier_name=tx.cashier_name,
        counter_number=tx.counter_number,
        payment_method=tx.payment_method,
        gross_amount=tx.gross_amount,
        discount_amount=tx.discount_amount,
        tax_amount=tx.tax_amount,
        net_amount=tx.net_amount,
        cost_amount=tx.cost_amount,
        status=tx.status,
        source=tx.source,
        is_demo=is_demo
    )
    db.add(pos_tx)

    # If Sale did not exist, create it
    if not existing_sale:
        sale = Sale(
            id=sale_id,
            store_id=tx.store_id,
            receipt_number=tx.receipt_number,
            total_amount=tx.net_amount,
            total_cost=tx.cost_amount,
            total_discount=tx.discount_amount,
            payment_method=tx.payment_method,
            counter_number=tx.counter_number,
            cashier_name=tx.cashier_name,
            timestamp=tx.timestamp,
            external_transaction_id=tx.external_transaction_id,
            is_demo=is_demo
        )
        db.add(sale)
    else:
        sale = existing_sale

    # Process items
    for item in tx.items:
        # Match or create product
        product = await get_or_create_product(
            store_id=tx.store_id,
            sku=item.sku,
            product_name=item.product_name,
            category_name=item.category,
            unit_price=item.unit_price,
            cost_price=item.cost_price,
            db=db
        )

        pos_item = POSTransactionItem(
            id=str(uuid.uuid4()),
            pos_transaction_id=pos_tx_id,
            store_id=tx.store_id,
            product_id=product.id,
            sku_raw=item.sku,
            product_name_raw=item.product_name,
            category_raw=item.category,
            quantity=item.quantity,
            unit_price=item.unit_price,
            cost_price=item.cost_price,
            discount_amount=item.discount,
            tax_amount=item.tax,
            total_price=item.total_price,
            is_mapped=True
        )
        db.add(pos_item)

        if not existing_sale:
            sale_item = SaleItem(
                id=str(uuid.uuid4()),
                sale_id=sale_id,
                product_id=product.id,
                quantity=item.quantity,
                unit_price=item.unit_price,
                cost_price=item.cost_price,
                discount=item.discount
            )
            db.add(sale_item)

    await db.flush()
    return pos_tx, sale, True
