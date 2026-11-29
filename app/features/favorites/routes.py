from flask import Blueprint, request

from app.features.favorites.controller import (
    add_favorite_request,
    get_favorites_request,
    remove_favorite_request,
)


favorites_bp = Blueprint("favorites", __name__, url_prefix="/api/favorites")


@favorites_bp.get("")
def get_favorites_route():
    return get_favorites_request()


@favorites_bp.post("/<int:product_id>")
def add_favorite_route(product_id):
    return add_favorite_request(product_id)


@favorites_bp.delete("/<int:product_id>")
def remove_favorite_route(product_id):
    return remove_favorite_request(product_id)
