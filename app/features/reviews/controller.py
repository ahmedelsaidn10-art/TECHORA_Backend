from app.features.reviews.service import (
    add_product_review,
    delete_product_review,
    get_product_reviews,
    update_product_review,
)


def get_product_reviews_request(product_id, params):
    return get_product_reviews(product_id, params)


def add_product_review_request(product_id, data):
    return add_product_review(product_id, data)


def update_product_review_request(product_id, review_id, data):
    return update_product_review(product_id, review_id, data)


def delete_product_review_request(product_id, review_id):
    return delete_product_review(product_id, review_id)
