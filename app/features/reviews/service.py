from sqlalchemy import func
from sqlalchemy.exc import IntegrityError

from app.core.responses import error_response, success_response
from app.extensions import db
from app.features.auth.service import get_authenticated_user
from app.features.products.models import Product
from app.features.reviews.models import ProductReview
from app.features.reviews.repository import (
    get_product_reviews_query,
    get_user_product_review,
)


def _review_data(review, current_user_id=None):
    return {
        "id": review.id,
        "productId": review.product_id,
        "name": review.user.name,
        "rating": review.rating,
        "title": review.title,
        "text": review.comment,
        "createdAt": review.created_at.isoformat() if review.created_at else None,
        "isMine": current_user_id == review.user_id,
    }


def _verified_user():
    user = get_authenticated_user()
    if not user:
        return None, error_response("You must be logged in to manage reviews.", 401, "AUTH_REQUIRED")
    if not user.email_verified:
        return None, error_response("Verify your email before managing reviews.", 403, "EMAIL_NOT_VERIFIED")
    return user, None


def _validate_review(data):
    try:
        rating = int(data.get("rating"))
    except (TypeError, ValueError):
        return None, None, None, error_response(
            "rating must be a whole number from 1 to 5.", 400, "INVALID_REVIEW"
        )
    if rating < 1 or rating > 5:
        return None, None, None, error_response(
            "rating must be a whole number from 1 to 5.", 400, "INVALID_REVIEW"
        )

    title = str(data.get("title") or "").strip()
    comment = str(data.get("text") or "").strip()
    if len(title) > 120:
        return None, None, None, error_response(
            "title must be 120 characters or fewer.", 400, "INVALID_REVIEW"
        )
    if len(comment) > 2000:
        return None, None, None, error_response(
            "text must be 2000 characters or fewer.", 400, "INVALID_REVIEW"
        )
    return rating, title, comment, None


def get_product_reviews(product_id, params):
    product = db.session.get(Product, product_id)
    if not product:
        return error_response("Product not found.", 404, "PRODUCT_NOT_FOUND")

    try:
        page = int(params.get("page", 1))
        limit = int(params.get("limit", 10))
    except (TypeError, ValueError):
        return error_response("page and limit must be numbers.", 400, "INVALID_PAGINATION")

    if page < 1 or limit < 1 or limit > 50:
        return error_response("page must be at least 1 and limit must be from 1 to 50.", 400, "INVALID_PAGINATION")

    query = get_product_reviews_query(product_id).order_by(
        ProductReview.created_at.desc(), ProductReview.id.desc()
    )
    total = query.count()
    reviews = query.offset((page - 1) * limit).limit(limit).all()
    average = db.session.query(func.avg(ProductReview.rating)).filter_by(
        product_id=product_id
    ).scalar()
    current_user = get_authenticated_user()
    current_user_id = current_user.id if current_user else None

    return success_response(
        "Product reviews loaded.",
        {
            "reviews": [_review_data(review, current_user_id) for review in reviews],
            "averageRating": round(float(average), 2) if average is not None else 0,
            "totalReviews": total,
            "pagination": {
                "page": page,
                "limit": limit,
                "total": total,
                "pages": (total + limit - 1) // limit,
            },
        },
    )


def add_product_review(product_id, data):
    user, error = _verified_user()
    if error:
        return error

    product = db.session.get(Product, product_id)
    if not product:
        return error_response("Product not found.", 404, "PRODUCT_NOT_FOUND")

    rating, title, comment, error = _validate_review(data)
    if error:
        return error

    if get_user_product_review(user.id, product_id):
        return error_response("You have already reviewed this product.", 409, "REVIEW_EXISTS")

    review = ProductReview(
        product_id=product_id,
        user_id=user.id,
        rating=rating,
        title=title,
        comment=comment,
    )
    db.session.add(review)
    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        return error_response("You have already reviewed this product.", 409, "REVIEW_EXISTS")

    return success_response(
        "Review added successfully.",
        {"review": _review_data(review, user.id)},
        201,
    )


def update_product_review(product_id, review_id, data):
    user, error = _verified_user()
    if error:
        return error

    review = ProductReview.query.filter_by(id=review_id, product_id=product_id).first()
    if not review:
        return error_response("Review not found.", 404, "REVIEW_NOT_FOUND")
    if review.user_id != user.id:
        return error_response("You can only edit your own review.", 403, "REVIEW_FORBIDDEN")

    rating, title, comment, error = _validate_review(data)
    if error:
        return error

    review.rating = rating
    review.title = title
    review.comment = comment
    db.session.commit()
    return success_response(
        "Review updated successfully.",
        {"review": _review_data(review, user.id)},
    )


def delete_product_review(product_id, review_id):
    user, error = _verified_user()
    if error:
        return error

    review = ProductReview.query.filter_by(id=review_id, product_id=product_id).first()
    if not review:
        return error_response("Review not found.", 404, "REVIEW_NOT_FOUND")
    if review.user_id != user.id:
        return error_response("You can only delete your own review.", 403, "REVIEW_FORBIDDEN")

    db.session.delete(review)
    db.session.commit()
    return success_response("Review deleted successfully.", {"reviewId": review_id})
