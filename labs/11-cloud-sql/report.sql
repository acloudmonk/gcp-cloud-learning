SELECT sku, item_name, quantity
FROM inventory
ORDER BY sku;

SELECT COUNT(*) AS item_types, SUM(quantity) AS total_units
FROM inventory;
