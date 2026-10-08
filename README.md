# Backend analítico: Producto más vendido del mes

## Endpoint

`GET /analytics/top-product`

El parámetro opcional `month` recibe el mes en formato `YYYY-MM`.
Si no se envía, se consulta el mes actual. La documentación interactiva queda
disponible en `/docs`.

## Integración de fuentes

- **SQL Server:** relaciona `order_details` con `sale_order`, filtra por
  `sale_order_date` y agrupa `order_details.product_id` sumando `quantity`.
- **MongoDB Atlas:** la colección `product` completa el nombre y la categoría
  usando `product_id` (o `code`/`_id` como compatibilidad).

Respuesta de ejemplo:

```json
{
  "indicator": "top_product_month",
  "title": "Producto más vendido del mes",
  "chart_type": "card",
  "data": {
    "product_id": "P001",
    "product": "Fertilizante orgánico",
    "category": "Fertilizantes",
    "quantity": 150
  },
  "sources": ["SQL Server", "MongoDB"],
  "month": "2026-10-01"
}
```

## Configuración

Crear un archivo `.env` (no se debe subir al repositorio):

```env
MONGO_URI=mongodb+srv://usuario:password@cluster.mongodb.net/
DATABASE_NAME=losqueensagro_db
SQL_SERVER_CONNECTION_STRING=DRIVER={ODBC Driver 18 for SQL Server};SERVER=localhost;DATABASE=ventas;UID=usuario;PWD=password;TrustServerCertificate=yes
SQL_SALES_ORDER_TABLE=sale_order
SQL_SALES_DETAIL_TABLE=order_details
SQL_SALES_PRODUCT_COLUMN=product_id
SQL_SALES_QUANTITY_COLUMN=quantity
SQL_SALES_DATE_COLUMN=sale_order_date
```

Instalar dependencias y ejecutar:

```powershell
pip install -r requirements.txt
uvicorn app.main:app --reload
```

Probar:

```text
http://127.0.0.1:8000/analytics/top-product?month=2026-10
http://127.0.0.1:8000/docs
```