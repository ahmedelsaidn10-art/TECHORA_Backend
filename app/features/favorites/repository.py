from app.features.favorites.models import Favorite


def get_user_favorite(user_id, product_id):
    return Favorite.query.filter_by(user_id=user_id, product_id=product_id).first()


def get_user_favorites_query(user_id):
    return Favorite.query.filter_by(user_id=user_id)
