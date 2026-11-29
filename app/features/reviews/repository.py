from app.features.reviews.models import ProductReview


def get_product_reviews_query(product_id):
    return ProductReview.query.filter_by(product_id=product_id)


def get_user_product_review(user_id, product_id):
    return ProductReview.query.filter_by(user_id=user_id, product_id=product_id).first()
