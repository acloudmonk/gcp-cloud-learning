BEGIN;

CREATE TABLE IF NOT EXISTS inventory (
    sku TEXT PRIMARY KEY,
    item_name TEXT NOT NULL,
    quantity INTEGER NOT NULL CHECK (quantity >= 0)
);

INSERT INTO inventory (sku, item_name, quantity)
VALUES
    ('NOTEBOOK', 'Notebook', 3),
    ('PENCIL', 'Pencil', 5),
    ('ERASER', 'Eraser', 2)
ON CONFLICT (sku) DO UPDATE SET
    item_name = EXCLUDED.item_name,
    quantity = EXCLUDED.quantity;

COMMIT;
