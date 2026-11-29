from app.features.products.service import create_product, get_product, get_products


def create_product_request(data):
    return create_product(data)


def get_products_request(params):
    return get_products(params)


def get_product_request(product_id):
    return get_product(product_id)
