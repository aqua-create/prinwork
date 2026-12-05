# ER-диаграмма базы данных Dota Shop

```mermaid
erDiagram
    users ||--o{ cart_items : "has in cart (1:N)"
    users ||--o{ orders : "places (1:N)"
    users ||--o{ notification_logs : "triggers (1:N)"
    users }o--o{ items : "owns in inventory (M:N via user_inventory)"

    promo_codes ||--o{ users : "applied to cart (1:N)"
    promo_codes ||--o{ orders : "applied to order (1:N)"

    items ||--o{ cart_items : "added to (1:N)"
    items ||--o{ order_items : "referenced in (1:N)"
    orders ||--|{ order_items : "contains (1:N)"

    users {
        int id PK
        varchar(50) username UK "NOT NULL"
        varchar(128) password "NOT NULL"
        varchar(20) role "NOT NULL, CHECK buyer/admin"
        numeric(12_2) balance "NOT NULL, CHECK >= 0"
        int cart_promo_code_id FK "NULL, ON DELETE SET NULL"
        timestamptz created_at "NOT NULL"
    }

    items {
        int id PK
        varchar(120) name "NOT NULL"
        varchar(80) hero "NOT NULL"
        varchar(40) rarity "NOT NULL"
        numeric(12_2) price "NOT NULL, CHECK > 0"
        varchar(255) image_url "NOT NULL"
    }

    user_inventory {
        int user_id PK, FK "ON DELETE CASCADE"
        int item_id PK, FK "ON DELETE CASCADE"
    }

    promo_codes {
        int id PK
        varchar(32) code UK "NOT NULL"
        numeric(5_2) discount_percent "NOT NULL, CHECK 1..90"
        boolean is_active "NOT NULL"
    }

    cart_items {
        int id PK
        int user_id FK "NOT NULL, ON DELETE CASCADE"
        int item_id FK "NOT NULL, ON DELETE CASCADE"
        int quantity "NOT NULL, CHECK > 0"
    }

    orders {
        int id PK
        int user_id FK "NOT NULL, ON DELETE CASCADE"
        int promo_code_id FK "NULL, ON DELETE SET NULL"
        varchar(32) track_number UK "NOT NULL"
        varchar(30) status "NOT NULL"
        numeric(12_2) subtotal "NOT NULL, CHECK >= 0"
        numeric(5_2) discount_percent "NOT NULL"
        numeric(12_2) total "NOT NULL, CHECK >= 0"
        timestamptz created_at "NOT NULL"
    }

    order_items {
        int id PK
        int order_id FK "NOT NULL, ON DELETE CASCADE"
        int item_id FK "NULL, ON DELETE SET NULL"
        varchar(120) item_name "NOT NULL"
        numeric(12_2) unit_price "NOT NULL, CHECK >= 0"
        int quantity "NOT NULL, CHECK > 0"
    }

    notification_logs {
        int id PK
        int user_id FK "NULL, ON DELETE SET NULL"
        varchar(50) event_type "NOT NULL"
        text message "NOT NULL"
        timestamptz created_at "NOT NULL"
    }
```

## Обоснование связей и каскадов

* **1:N с `ON DELETE CASCADE` (`users -> cart_items`, `users -> orders`, `orders -> order_items`, `items -> cart_items`):** зависимые строки не имеют смысла без родительской сущности, поэтому удаляются каскадно.
* **1:N с `ON DELETE SET NULL` (`promo_codes -> orders`, `promo_codes -> users`, `items -> order_items`, `users -> notification_logs`):** история оплаченных заказов и журнал уведомлений администратора не должны стираться при удалении промокода, товара из каталога или учётной записи.
* **M:N (`users <-> items` через `user_inventory`):** инвентарь купленных предметов — один игрок может владеть множеством скинов, и один скин может принадлежать множеству игроков.
* **Ограничения целостности:** `UNIQUE(user_id, item_id)` в `cart_items` исключает дубликаты товаров в корзине; `CHECK`-ограничения 
защищают от отрицательного баланса, нулевой цены и некорректных ролей/статусов.
