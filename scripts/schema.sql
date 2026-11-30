-- 仅用于本地示例库重建；生产脚本禁止这样 DROP
DROP TABLE IF EXISTS orders,products,customers CASCADE;

CREATE TABLE customers (
    customer_id SERIAL PRIMARY KEY ,
    customer_name TEXT NOT NULL,
    city    TEXT NOT NULL
);

CREATE TABLE  products (
    product_id SERIAL PRIMARY KEY,
    product_name TEXT NOT NULL ,
    category TEXT NOT NULL ,
    unit_price NUMERIC(10,2) NOT NULL CHECK ( unit_price >=0 )
);

CREATE TABLE orders (
    order_id     SERIAL PRIMARY KEY,
    customer_id  INTEGER NOT NULL REFERENCES customers(customer_id),
    product_id   INTEGER NOT NULL REFERENCES products(product_id),
    quantity     INTEGER NOT NULL CHECK (quantity > 0),
    amount       NUMERIC(10, 2) NOT NULL CHECK (amount >= 0),
    order_date   DATE NOT NULL
);

CREATE INDEX idx_orders_order_date   ON orders(order_date);
CREATE INDEX idx_orders_customer_id  ON orders(customer_id);
CREATE INDEX idx_products_category   ON products(category);