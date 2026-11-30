from decimal import Decimal, InvalidOperation

from sqlalchemy import or_

from app.core.responses import error_response, success_response
from app.extensions import db
from app.features.auth.service import get_authenticated_user
from app.features.products.models import Product
from app.features.reviews.models import ProductReview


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



def _product_data(product, review_stats=None):
    rating = float(product.rating)
    review_count = product.reviews
    if review_stats:
        average, count = review_stats
        if count:
            rating = round(float(average), 2)
            review_count = int(count)

    return {
        "id": product.id,
        "name": product.name,
        "brand": product.brand,
        "category": product.category,
        "price": float(product.price),
        "priceEgp": float(product.price_egp) if product.price_egp is not None else None,
        "rating": rating,
        "reviews": review_count,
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
    brands = params.getlist("brand") if hasattr(params, "getlist") else []
    if search:
        pattern = f"%{search}%"
        query = query.filter(
            or_(
                Product.name.ilike(pattern),
                Product.brand.ilike(pattern),
                Product.category.ilike(pattern),
                Product.specs.ilike(pattern),
            )
        )
    if category:
        query = query.filter(Product.category.ilike(category))
    if brands:
        query = query.filter(Product.brand.in_(brands))

    display_price = db.func.coalesce(Product.price_egp, Product.price)
    try:
        minimum = params.get("min_price")
        maximum = params.get("max_price")
        min_price = Decimal(minimum) if minimum not in (None, "") else None
        max_price = Decimal(maximum) if maximum not in (None, "") else None
    except (InvalidOperation, ValueError, TypeError):
        return error_response("Price filters must be numbers.", 400, "INVALID_PRICE_FILTER")
    if any(value is not None and (not value.is_finite() or value < 0) for value in (min_price, max_price)):
        return error_response("Price filters must be non-negative numbers.", 400, "INVALID_PRICE_FILTER")
    if min_price is not None and max_price is not None and min_price > max_price:
        return error_response("Minimum price cannot exceed maximum price.", 400, "INVALID_PRICE_FILTER")
    if min_price is not None:
        query = query.filter(display_price >= min_price)
    if max_price is not None:
        query = query.filter(display_price <= max_price)

    sort = params.get("sort", "").strip()
    if sort == "price-asc":
        query = query.order_by(display_price.asc(), Product.id.asc())
    elif sort == "price-desc":
        query = query.order_by(display_price.desc(), Product.id.asc())
    elif sort == "rating":
        review_stats_for_sort = (
            db.session.query(
                ProductReview.product_id.label("product_id"),
                db.func.avg(ProductReview.rating).label("average_rating"),
            )
            .group_by(ProductReview.product_id)
            .subquery()
        )
        query = query.outerjoin(
            review_stats_for_sort,
            review_stats_for_sort.c.product_id == Product.id,
        ).order_by(
            db.func.coalesce(review_stats_for_sort.c.average_rating, Product.rating).desc(),
            Product.id.asc(),
        )
    elif sort == "name":
        query = query.order_by(Product.name.asc(), Product.id.asc())
    elif sort == "newest":
        query = query.order_by(Product.id.desc())
    elif sort in ("", "recommended"):
        query = query.order_by(Product.id.asc())
    else:
        return error_response("sort must be price-asc, price-desc, rating, name, or newest.", 400, "INVALID_SORT")

    total = query.order_by(None).count()
    products = query.offset((page - 1) * limit).limit(limit).all()
    review_stats = {}
    if products:
        rows = (
            db.session.query(
                ProductReview.product_id,
                db.func.avg(ProductReview.rating),
                db.func.count(ProductReview.id),
            )
            .filter(ProductReview.product_id.in_([product.id for product in products]))
            .group_by(ProductReview.product_id)
            .all()
        )
        review_stats = {product_id: (average, count) for product_id, average, count in rows}

    result = {
        "products": [_product_data(product, review_stats.get(product.id)) for product in products],
        "pagination": {
            "page": page,
            "limit": limit,
            "total": total,
            "pages": (total + limit - 1) // limit,
        },
    }
    if params.get("include_filters") == "1":
        price_min, price_max = db.session.query(
            db.func.min(display_price), db.func.max(display_price)
        ).one()
        result["filters"] = {
            "categories": [row[0] for row in db.session.query(Product.category).distinct().order_by(Product.category).all()],
            "brands": [row[0] for row in db.session.query(Product.brand).distinct().order_by(Product.brand).all()],
            "minPrice": float(price_min or 0),
            "maxPrice": float(price_max or 0),
        }
    return success_response("Products loaded.", result)


def get_product(product_id):
    product = Product.query.get(product_id)
    if not product:
        return error_response("Product not found.", 404, "PRODUCT_NOT_FOUND")
    review_stats = (
        db.session.query(
            db.func.avg(ProductReview.rating),
            db.func.count(ProductReview.id),
        )
        .filter(ProductReview.product_id == product.id)
        .first()
    )
    return success_response("Product loaded.", _product_data(product, review_stats))
