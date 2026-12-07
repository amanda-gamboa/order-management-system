"""Handle product database persistence operations."""

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.product import Product


def add_products(session: Session, products: list[Product]) -> list[Product]:
    """Add products to the SQLAlchemy session and flush changes to the database.

    Args:
        session: SQLAlchemy session to which the products are added.
        products: List of product instances to add.

    Returns:
        The list of products added to the session.
    """

    session.add_all(products)
    session.flush()

    return products


def get_products_by_id(session: Session, product_ids: list[int]) -> list[Product]:
    """Retrieve products from the database matching the provided IDs.

    Args:
        session: SQLAlchemy session used to execute the query.
        product_ids: List of product IDs to search for.

    Returns:
        A list of matching Product instances.
    """

    stmt = select(Product).where(Product.id.in_(product_ids))
    return list(session.scalars(stmt).all())
