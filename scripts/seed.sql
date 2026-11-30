-- 示例数据，供 D-1 ~ D-4 验收场景使用
INSERT INTO customers (customer_id, customer_name, city) VALUES
(1, '张伟', '北京'), (2, '李娜', '上海'), (3, '王强', '深圳'),
(4, '刘敏', '广州'), (5, '陈杰', '杭州');

INSERT INTO products (product_id, product_name, category, unit_price) VALUES
(1, '无线鼠标', '电子产品', 129.00), (2, '机械键盘', '电子产品', 399.00),
(3, '蓝牙耳机', '电子产品', 259.00), (4, '台灯', '家居', 89.00),
(5, '收纳盒', '家居', 45.00), (6, 'SQL 入门', '图书', 68.00);

INSERT INTO orders (customer_id, product_id, quantity, amount, order_date) VALUES
(1, 2, 2,  798.00, '2023-03-15'), (2, 3, 1,  259.00, '2023-05-20'),
(3, 4, 3,  267.00, '2023-07-08'), (4, 6, 2,  136.00, '2023-08-11'),
(5, 1, 2,  258.00, '2023-09-02'), (1, 5, 4,  180.00, '2023-10-19'),
(2, 6, 1,   68.00, '2023-11-23'), (3, 1, 1,  129.00, '2023-12-05'),
(1, 2, 3, 1197.00, '2024-01-18'), (2, 3, 2,  518.00, '2024-02-14'),
(3, 4, 4,  356.00, '2024-03-22'), (4, 6, 3,  204.00, '2024-04-09'),
(5, 1, 3,  387.00, '2024-05-30'), (1, 5, 5,  225.00, '2024-06-12'),
(2, 2, 1,  399.00, '2024-08-07'), (3, 3, 2,  518.00, '2024-11-03');

SELECT setval(pg_get_serial_sequence('customers','customer_id'), (SELECT MAX(customer_id) FROM customers));
SELECT setval(pg_get_serial_sequence('products','product_id'), (SELECT MAX(product_id) FROM products));
SELECT setval(pg_get_serial_sequence('orders','order_id'), (SELECT MAX(order_id) FROM orders));
