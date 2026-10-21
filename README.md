# Backend analítico: Los Queens Agro S.A.C

## Ejecución

La documentación interactiva queda disponible en `/docs`.

```powershell
pip install -r requirements.txt
uvicorn app.main:app --reload
```

## Indicadores disponibles

La API expone seis indicadores por cada documento analítico. Los indicadores
de cada colección son:

- **Productos:** `/products/analytics/price-range-summary`,
  `/products/analytics/inventory-summary` y
  `/products/analytics/expiration-summary`.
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
```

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
