from flask import request

from app.features.favorites.service import add_favorite, get_favorites, remove_favorite


def get_favorites_request():
    return get_favorites(request.args)


def add_favorite_request(product_id):
    return add_favorite(product_id)


def remove_favorite_request(product_id):
    return remove_favorite(product_id)
