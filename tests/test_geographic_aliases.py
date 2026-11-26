"""Compatibility tests for English geographic identifiers and API aliases."""

import unittest

from app.models.person_model import PersonResponse
from app.models.supplier_model import (
    GeographicLocationResponse,
    SupplierResponse,
)


class TestGeographicCompatibility(unittest.TestCase):
    def test_person_field_keeps_legacy_api_key(self) -> None:
        person = PersonResponse.model_validate(
            {
                "_id": "person-1",
                "name": "Ana",
                "last_name": "Lopez",
                "ubigeo_code": "010101",
                "role": "CLI",
            }
        )

        self.assertEqual(person.geographic_code, "010101")
        self.assertEqual(person.model_dump(by_alias=True)["ubigeo_code"], "010101")
        self.assertNotIn("geographic_code", person.model_dump(by_alias=True))

    def test_supplier_model_and_location_use_english_names(self) -> None:
        supplier = SupplierResponse.model_validate(
            {
                "_id": "supplier-1",
                "commercial_name": "Agro",
                "ruc": "20123456789",
                "ubigeo_code": "010101",
            }
        )

        self.assertEqual(supplier.geographic_code, "010101")
        self.assertEqual(supplier.model_dump(by_alias=True)["ubigeo_code"], "010101")
        self.assertEqual(GeographicLocationResponse(region="Lima").region, "Lima")
