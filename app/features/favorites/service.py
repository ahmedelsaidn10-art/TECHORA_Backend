from app.core.responses import error_response, success_response
from app.extensions import db
from app.features.auth.service import get_authenticated_user
from app.features.favorites.models import Favorite
from app.features.favorites.repository import (
    get_user_favorite,
    get_user_favorites_query,
)
from app.features.products.models import Product
from app.features.products.service import _product_data


SORT_OPTIONS = {"price-asc", "price-desc", "newest", "rating"}


def _verified_user():
    user = get_authenticated_user()
    if not user:
        return None, error_response("You must be logged in.", 401, "AUTH_REQUIRED")
    if not user.email_verified:
        return None, error_response("Verify your email before using favorites.", 403, "EMAIL_NOT_VERIFIED")
    return user, None


def get_favorites(params):
    user, error = _verified_user()
    if error:
        return error

    try:
        page = int(params.get("page", 1))
        limit = int(params.get("limit", 12))
    except (TypeError, ValueError):
        return error_response("page and limit must be numbers.", 400, "INVALID_PAGINATION")

    if page < 1 or limit < 1 or limit > 50:
        return error_response("page must be at least 1 and limit must be from 1 to 50.", 400, "INVALID_PAGINATION")

    sort = str(params.get("sort", "newest")).strip()
    if sort not in SORT_OPTIONS:
        return error_response(
            "sort must be price-asc, price-desc, newest, or rating.",
            400,
            "INVALID_SORT",
        )

    query = get_user_favorites_query(user.id).join(Product)
    if sort == "price-asc":
        query = query.order_by(Product.price.asc(), Favorite.created_at.desc())
    elif sort == "price-desc":
        query = query.order_by(Product.price.desc(), Favorite.created_at.desc())
    elif sort == "rating":
        query = query.order_by(Product.rating.desc(), Favorite.created_at.desc())
    else:
        query = query.order_by(Favorite.created_at.desc(), Product.id.desc())

    total = query.count()
    favorites = query.offset((page - 1) * limit).limit(limit).all()
    items = []
    for favorite in favorites:
        product = _product_data(favorite.product)
        product["favoritedAt"] = favorite.created_at.isoformat() if favorite.created_at else None
        items.append(product)

    return success_response(
        "Favorites loaded.",
        {
            "favorites": items,
            "pagination": {
                "page": page,
                "limit": limit,
                "total": total,
                "pages": (total + limit - 1) // limit,
            },
            "sort": sort,
        },
    )


def add_favorite(product_id):
    user, error = _verified_user()
    if error:
        return error

    product = db.session.get(Product, product_id)
    if not product:
        return error_response("Product not found.", 404, "PRODUCT_NOT_FOUND")

    if get_user_favorite(user.id, product_id):
        return error_response("This product is already in your favorites.", 409, "FAVORITE_EXISTS")

    favorite = Favorite(user_id=user.id, product_id=product_id)
    db.session.add(favorite)
    db.session.commit()

    return success_response(
        "Product added to favorites.",
        {"productId": product_id},
        201,
    )


def remove_favorite(product_id):
    user, error = _verified_user()
    if error:
        return error

    favorite = get_user_favorite(user.id, product_id)
    if not favorite:
        return error_response("This product is not in your favorites.", 404, "FAVORITE_NOT_FOUND")

    db.session.delete(favorite)
    db.session.commit()
    return success_response("Product removed from favorites.", {"productId": product_id})
