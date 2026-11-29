from flask import Blueprint, request

from app.features.products.controller import (
    create_product_request,
    get_product_request,
    get_products_request,
)


products_bp = Blueprint("products", __name__, url_prefix="/api/products")


@products_bp.get("")
def get_products_route():
    return get_products_request(request.args)


@products_bp.get("/<int:product_id>")
def get_product_route(product_id):
    return get_product_request(product_id)


@products_bp.post("")
def create_product_route():
    return create_product_request(request.get_json(silent=True) or {})
