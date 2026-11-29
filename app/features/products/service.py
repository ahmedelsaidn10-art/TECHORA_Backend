from decimal import Decimal, InvalidOperation

from sqlalchemy import or_

from app.core.responses import error_response, success_response
from app.extensions import db
from app.features.auth.service import get_authenticated_user
from app.features.products.models import Product


def _money(value, field, required=False):
    if value is None and not required:
        return None, None
    try:
        amount = Decimal(str(value))
    except (InvalidOperation, ValueError, TypeError):
        return None, error_response(f"{field} must be a number.", 400, "INVALID_PRODUCT")
    if not amount.is_finite() or amount < 0:
        return None, error_response(f"{field} must be a positive number.", 400, "INVALID_PRODUCT")
    return amount, None


def create_product(data):
    user = get_authenticated_user()
    if not user:
        return error_response("You must be logged in.", 401, "AUTH_REQUIRED")
    if user.role != "admin":
        return error_response("Only admins can add products.", 403, "ADMIN_REQUIRED")

    name = str(data.get("name", "")).strip()
    brand = str(data.get("brand", "")).strip()
    category = str(data.get("category", "")).strip()
    image = str(data.get("image", "")).strip()

    required_fields = {"name": name, "brand": brand, "category": category, "image": image}
    if any(not value for value in required_fields.values()):
        return error_response("name, brand, category, and image are required.", 400, "INVALID_PRODUCT")
    if len(name) > 200 or len(brand) > 120 or len(category) > 80 or len(image) > 500:
        return error_response("One or more product fields exceed the allowed length.", 400, "INVALID_PRODUCT")
    price, error = _money(data.get("price"), "price", required=True)
    if error:
        return error
    price_egp, error = _money(data.get("priceEgp", data.get("price_egp")), "priceEgp")
    if error:
        return error

    try:
        rating = float(data.get("rating", 0))
        reviews = int(data.get("reviews", 0))
    except (TypeError, ValueError):
        return error_response("rating and reviews must be numbers.", 400, "INVALID_PRODUCT")
    if not 0 <= rating <= 5 or reviews < 0:
        return error_response("rating must be from 0 to 5 and reviews cannot be negative.", 400, "INVALID_PRODUCT")

    gallery = data.get("gallery", [])
    details = data.get("details", {})
    specs = data.get("specs")
    if not isinstance(gallery, list) or not isinstance(details, dict):
        return error_response("gallery must be a list and details must be an object.", 400, "INVALID_PRODUCT")
    if specs is not None and not isinstance(specs, str):
        return error_response("specs must be text.", 400, "INVALID_PRODUCT")

    product = Product(
        name=name,
        brand=brand,
        category=category,
        price=price,
        price_egp=price_egp,
        rating=rating,
        reviews=reviews,
        specs=specs,
        image=image,
        badge=data.get("badge"),
        gallery=gallery,
        details=details,
    )
    db.session.add(product)
    db.session.commit()

    return success_response("Product added successfully.", _product_data(product), 201)



def _product_data(product):
    return {
        "id": product.id,
        "name": product.name,
        "brand": product.brand,
        "category": product.category,
        "price": float(product.price),
        "priceEgp": float(product.price_egp) if product.price_egp is not None else None,
        "rating": float(product.rating),
        "reviews": product.reviews,
        "specs": product.specs,
        "image": product.image,
        "badge": product.badge,
        "gallery": product.gallery,
        "details": product.details,
    }


def get_products(params):
    try:
        page = int(params.get("page", 1))
        limit = int(params.get("limit", 12))
    except (TypeError, ValueError):
        return error_response("page and limit must be numbers.", 400, "INVALID_PAGINATION")

    if page < 1 or limit < 1 or limit > 50:
        return error_response("page must be at least 1 and limit must be from 1 to 50.", 400, "INVALID_PAGINATION")

    query = Product.query
    search = params.get("q", "").strip()
    category = params.get("category", "").strip()
    if search:
        pattern = f"%{search}%"
        query = query.filter(
            or_(
                Product.name.ilike(pattern),
                Product.brand.ilike(pattern),
                Product.category.ilike(pattern),
            )
        )
    if category:
        query = query.filter(Product.category.ilike(category))

    sort = params.get("sort", "").strip()
    if sort == "price-asc":
        query = query.order_by(Product.price.asc())
    elif sort == "price-desc":
        query = query.order_by(Product.price.desc())
    elif sort == "rating":
        query = query.order_by(Product.rating.desc())
    elif sort == "name":
        query = query.order_by(Product.name.asc())
    elif sort:
        return error_response("sort must be price-asc, price-desc, rating, or name.", 400, "INVALID_SORT")
    else:
        query = query.order_by(Product.id.asc())

    total = query.count()
    products = query.offset((page - 1) * limit).limit(limit).all()
    return success_response(
        "Products loaded.",
        {
            "products": [_product_data(product) for product in products],
            "pagination": {
                "page": page,
                "limit": limit,
                "total": total,
                "pages": (total + limit - 1) // limit,
            },
        },
    )


def get_product(product_id):
    product = Product.query.get(product_id)
    if not product:
        return error_response("Product not found.", 404, "PRODUCT_NOT_FOUND")
    return success_response("Product loaded.", _product_data(product))
