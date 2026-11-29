from flask import Blueprint, request

from app.features.reviews.controller import (
    add_product_review_request,
    delete_product_review_request,
    get_product_reviews_request,
    update_product_review_request,
)


reviews_bp = Blueprint("reviews", __name__, url_prefix="/api/products")


@reviews_bp.get("/<int:product_id>/reviews")
def get_product_reviews_route(product_id):
    return get_product_reviews_request(product_id, request.args)


@reviews_bp.post("/<int:product_id>/reviews")
def add_product_review_route(product_id):
    return add_product_review_request(product_id, request.get_json(silent=True) or {})


@reviews_bp.put("/<int:product_id>/reviews/<int:review_id>")
def update_product_review_route(product_id, review_id):
    return update_product_review_request(
        product_id, review_id, request.get_json(silent=True) or {}
    )


@reviews_bp.delete("/<int:product_id>/reviews/<int:review_id>")
def delete_product_review_route(product_id, review_id):
    return delete_product_review_request(product_id, review_id)
