import asyncio
import yaml
import os
from sqlalchemy.future import select
from fastapi_arca.database import AsyncSessionLocal
from fastapi_arca.models import (
    ReceiptType,
    ConceptType,
    DocumentType,
    VatType,
    TaxType,
    CurrencyType,
    OptionalType,
    ClientVatCondition,
)

MODEL_MAPPING = {
    "afip.receipttype": ReceiptType,
    "afip.concepttype": ConceptType,
    "afip.documenttype": DocumentType,
    "afip.vattype": VatType,
    "afip.taxtype": TaxType,
    "afip.currencytype": CurrencyType,
    "afip.optionaltype": OptionalType,
    "afip.clientvatcondition": ClientVatCondition,
}

FIXTURE_DIR = "fastapi_arca/fixtures"


async def load_fixture(session, filename, model_class):
    print(f"Loading {filename} into {model_class.__name__}...")
    with open(filename, "r") as f:
        data = yaml.safe_load(f)

    for item in data:
        fields = item["fields"]

        # Check if exists by code
        stmt = select(model_class).where(model_class.code == fields["code"])
        result = await session.execute(stmt)
        existing = result.scalar_one_or_none()

        if existing:
            # Update fields
            for k, v in fields.items():
                if hasattr(existing, k):
                    setattr(existing, k, v)
        else:
            # Create new
            # Filter fields to only those in the model (ignoring 'model' key from yaml wrapper if present, though structure is list of objects)
            # The structure is list of objects with "model" and "fields" keys.
            # We already extracted "fields".
            # We need to ensure keys match model columns.
            # Some fields might need type conversion? Code is string in DB, string in YAML.
            # Dates in YAML might be strings, SQLAlchemy handles ISO strings usually, but let's check.
            # Fixtures seem to have simple fields.

            # Note: GenericArcaType has valid_from/valid_to.
            # ClientVatCondition has cmp_clase.

            obj = model_class(**fields)
            session.add(obj)

    await session.commit()
    print(f"Finished {model_class.__name__}")


async def main():
    async with AsyncSessionLocal() as session:
        files = [f for f in os.listdir(FIXTURE_DIR) if f.endswith(".yaml")]

        for filename in files:
            path = os.path.join(FIXTURE_DIR, filename)
            # We need to know which model this file corresponds to.
            # Usually the file content has the model name.
            # Let's peek at the first item.
            with open(path, "r") as f:
                # Read just enough to get the model
                # Actually safe_load is fine for these small files
                data = yaml.safe_load(f)
                if not data:
                    continue
                model_name = data[0].get("model")

                if model_name in MODEL_MAPPING:
                    await load_fixture(session, path, MODEL_MAPPING[model_name])
                else:
                    print(f"Skipping {filename}: Unknown model {model_name}")


if __name__ == "__main__":
    asyncio.run(main())
