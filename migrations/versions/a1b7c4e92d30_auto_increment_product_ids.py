"""make product ids database generated integers

Revision ID: a1b7c4e92d30
Revises: 6d8a42ce91f0
Create Date: 2026-11-29
"""
from alembic import op
import sqlalchemy as sa


revision = "a1b7c4e92d30"
down_revision = "6d8a42ce91f0"
branch_labels = None
depends_on = None


def upgrade():
    # TiDB cannot change the type of a clustered primary key in place.
    # Rebuild the tables while mapping old product IDs to generated integers.
    connection = op.get_bind()
    connection.exec_driver_sql(
        """
        CREATE TABLE products_new (
            id INT NOT NULL AUTO_INCREMENT,
            legacy_id VARCHAR(120) NOT NULL,
            name VARCHAR(200) NOT NULL,
            brand VARCHAR(120) NOT NULL,
            category VARCHAR(80) NOT NULL,
            price DECIMAL(12, 2) NOT NULL,
            price_egp DECIMAL(12, 2) NULL,
            rating DECIMAL(3, 2) NOT NULL,
            reviews INT NOT NULL,
            specs TEXT NULL,
            image VARCHAR(500) NOT NULL,
            badge VARCHAR(120) NULL,
            gallery JSON NOT NULL,
            details JSON NOT NULL,
            PRIMARY KEY (id),
            UNIQUE KEY uq_products_legacy_id (legacy_id),
            KEY ix_products_brand (brand),
            KEY ix_products_category (category)
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
        """
    )
    connection.exec_driver_sql(
        """
        INSERT INTO products_new (
            legacy_id, name, brand, category, price, price_egp, rating,
            reviews, specs, image, badge, gallery, details
        )
        SELECT id, name, brand, category, price, price_egp, rating,
               reviews, specs, image, badge, gallery, details
        FROM products
        """
    )
    connection.exec_driver_sql(
        """
        CREATE TABLE favorites_data (
            user_id INT NOT NULL,
            product_id INT NOT NULL,
            created_at DATETIME NOT NULL
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
        """
    )
    connection.exec_driver_sql(
        """
        INSERT INTO favorites_data (user_id, product_id, created_at)
        SELECT favorites.user_id, products_new.id, favorites.created_at
        FROM favorites
        JOIN products_new ON products_new.legacy_id = favorites.product_id
        """
    )
    connection.exec_driver_sql("DROP TABLE favorites")
    connection.exec_driver_sql("DROP TABLE products")
    connection.exec_driver_sql("ALTER TABLE products_new DROP INDEX uq_products_legacy_id, DROP COLUMN legacy_id")
    connection.exec_driver_sql("RENAME TABLE products_new TO products")
    connection.exec_driver_sql(
        """
        CREATE TABLE favorites (
            user_id INT NOT NULL,
            product_id INT NOT NULL,
            created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
            PRIMARY KEY (user_id, product_id),
            CONSTRAINT fk_favorites_product_id_products
                FOREIGN KEY (product_id) REFERENCES products (id) ON DELETE CASCADE,
            CONSTRAINT fk_favorites_user_id_users
                FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
        """
    )
    connection.exec_driver_sql(
        """
        INSERT INTO favorites (user_id, product_id, created_at)
        SELECT user_id, product_id, created_at FROM favorites_data
        """
    )
    connection.exec_driver_sql("DROP TABLE favorites_data")


def downgrade():
    op.drop_constraint("fk_favorites_product_id_products", "favorites", type_="foreignkey")
    op.alter_column(
        "products",
        "id",
        existing_type=sa.Integer(),
        type_=sa.String(length=120),
        existing_nullable=False,
        autoincrement=False,
    )
    op.alter_column(
        "favorites",
        "product_id",
        existing_type=sa.Integer(),
        type_=sa.String(length=120),
        existing_nullable=False,
    )
    op.create_foreign_key(
        "favorites_ibfk_1",
        "favorites",
        "products",
        ["product_id"],
        ["id"],
        ondelete="CASCADE",
    )
