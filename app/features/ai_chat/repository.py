from app.features.products.models import Product


def get_catalog_products():
    return Product.query.order_by(Product.id.asc()).limit(100).all()
