# Backend analítico: Los Queens Agro S.A.C

## Ejecución

La documentación interactiva queda disponible en `/docs`.

```powershell
pip install -r requirements.txt
uvicorn app.main:app --reload
```

Copy `.env.example` to `.env` and set the connection values required for your
environment. Keep `.env` local; only the placeholder `.env.example` belongs in
version control.

## Indicadores disponibles

La API expone seis indicadores por cada documento analítico. Los indicadores
de cada colección son:

- **Productos:** `/products/analytics/price-range-summary`,
  `/products/analytics/inventory-summary` y
  `/products/analytics/expiration-summary`, además de
  `/products/analytics/sales-summary`.
- **Proveedores:** `/suppliers/analytics/contact-coverage-summary`,
  `/suppliers/analytics/province-summary` y
  `/suppliers/analytics/completeness-summary`.
- **Personas:** `/persons/analytics/contact-summary`,
  `/persons/analytics/role-location-summary` y
  `/persons/analytics/document-summary`.

Cada ruta devuelve una lista JSON tipada y queda disponible en Swagger en
`/docs`, desde donde puede ejecutarse con **Try it out**. También puede
probarse en Postman usando la misma URL base, por ejemplo:

```text
GET http://127.0.0.1:8000/products/analytics/price-range-summary
GET http://127.0.0.1:8000/suppliers/analytics/contact-coverage-summary
GET http://127.0.0.1:8000/persons/analytics/document-summary
GET http://127.0.0.1:8000/products/analytics/sales-summary?status=A
GET http://127.0.0.1:8000/suppliers/analytics/province-summary?region=Lima&min_suppliers=1
GET http://127.0.0.1:8000/sales/analytics/monthly-summary?months=12
GET http://127.0.0.1:8000/stocks/analytics/warehouse-summary
GET http://127.0.0.1:8000/stock-movements/analytics/type-summary
```

### Indicadores de ventas, stock y movimientos

Para el dashboard general, la API agrega ventas por mes y método de pago en los
últimos 1 a 60 meses. También resume existencias activas por almacén y movimientos
por tipo, incluyendo tanto el número de registros como las unidades. Estas rutas
están agrupadas bajo `/sales/analytics`, `/stocks/analytics` y
`/stock-movements/analytics`.

### Distribución de proveedores por provincia en MongoDB

El endpoint `/suppliers/analytics/province-summary` agrupa proveedores por provincia
vinculando la colección `supplier` con `ubigeo` mediante un pipeline de agregación de MongoDB.
Acepta los parámetros dinámicos `region` (nombre de región), `province` (nombre o coincidencia de provincia)
y `min_suppliers` (cantidad mínima de proveedores como filtro post-agregación, entero >= 1).

### Ventas de productos en SQL Server

El endpoint `/products/analytics/sales-summary` consulta `order_details` y
`sale_order`, agrupando por `product_id` y calculando órdenes, unidades y
ventas totales. Acepta `product_id`, `status`, `date_from` y `date_to`.
`date_to` es exclusivo. La fecha debe enviarse en ISO-8601, por ejemplo
`2026-01-01T00:00:00`.

La conexión se configura únicamente con variables de entorno. Para SQL Server
local se usan los valores del archivo `.env.example` (`localhost`, puerto
`1433` y autenticación integrada). Para Amazon RDS se cambia
`SQLSERVER_HOST`, `SQLSERVER_USERNAME`, `SQLSERVER_PASSWORD`,
`SQLSERVER_ENCRYPT=true` y `SQLSERVER_TRUST_SERVER_CERTIFICATE=false`.
También debe estar instalado el controlador `ODBC Driver 18 for SQL Server`.

En macOS, además de instalar las dependencias Python, instala unixODBC y el
controlador de Microsoft antes de iniciar la API:

```bash
brew install unixodbc
brew tap microsoft/mssql-release https://github.com/Microsoft/homebrew-mssql-release
HOMEBREW_ACCEPT_EULA=Y brew install msodbcsql18
source .venv/bin/activate
python -m pip install -r requirements.txt
python -c "import pyodbc; print(pyodbc.version, pyodbc.drivers())"
```

La imagen Docker instala unixODBC y ODBC Driver 18 automáticamente. Si cambias
el Dockerfile, reconstruye la imagen de la API para que los paquetes se incluyan.

## Conexión desde Docker, EC2 y MongoDB Atlas

La aplicación conserva una única variable `MONGO_URI`. Para MongoDB Atlas se
usa normalmente una URI `mongodb+srv://`; para una instancia MongoDB alojada
en EC2 se usa una URI `mongodb://` con el host o IP accesible. El código activa
TLS y el certificado `certifi` automáticamente para Atlas o cuando la URI
incluye `tls=true`/`ssl=true`; no es necesario agregar paquetes.

En EC2 también se debe permitir el puerto de MongoDB únicamente desde los
orígenes necesarios mediante el security group. En Atlas se debe agregar la
IP pública de EC2 a la Network Access List. Nunca se deben subir las credenciales
del archivo `.env`.

Para construir y ejecutar la imagen sin copiar `.env` dentro de ella:

```powershell
docker build -t losqueensagro-api .
docker run --name losqueensagro-api --env-file .env -p 8000:8000 losqueensagro-api
```
