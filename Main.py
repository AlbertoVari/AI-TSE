import os
from enum import Enum
from typing import List, Optional, Literal

import httpx
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field


# ---------------------------------------------------------
# Configurazione TeamSystem Smart Services
# ---------------------------------------------------------

TSE_BASE_URL = os.getenv(
    "TSE_BASE_URL",
    "https://tse.smart-api.teamsystem.cloud"
)

TSE_PRODUCT = os.getenv("TSE_PRODUCT", "enterprise")
TSE_VERSION = os.getenv("TSE_VERSION", "v1")
TSE_COMPANY_ID = os.getenv("TSE_COMPANY_ID", "YOUR_COMPANY_ID")
TSE_TOKEN = os.getenv("TSE_TOKEN", "YOUR_API_KEY")

# Metti True per provare il middleware senza chiamare davvero TeamSystem
MOCK_SMART_SERVICES = os.getenv("MOCK_SMART_SERVICES", "true").lower() == "true"


app = FastAPI(
    title="TeamSystem Warehouse Anomaly Checker",
    version="1.0.0"
)


# ---------------------------------------------------------
# Modelli dati
# ---------------------------------------------------------

class MovementType(str, Enum):
    CARICO_DA_DDT = "CARICO_DA_DDT"
    SCARICO = "SCARICO"
    TRASFERIMENTO = "TRASFERIMENTO"


class TerminalMovement(BaseModel):
    article_code: str = Field(..., examples=["ART-00123"])
    supplier_id: str = Field(..., examples=["FORN-045"])
    quantity: float = Field(..., examples=[1200])
    warehouse: str = Field(..., examples=["MAG01"])
    location: str = Field(..., examples=["B-99-03"])
    movement_type: MovementType = Field(..., examples=["CARICO_DA_DDT"])


class SmartArticle(BaseModel):
    id: str
    code: str
    description: str
    unit_of_measure: str

    preferred_supplier_ids: List[str] = []
    allowed_supplier_ids: List[str] = []
    allowed_warehouses: List[str] = []
    allowed_locations: List[str] = []

    max_single_movement_qty: Optional[float] = None
    expected_supplier_categories: List[str] = []


class SmartSupplier(BaseModel):
    id: str
    code: str
    business_name: str
    categories: List[str] = []
    enabled: bool = True


class HistoricalProfile(BaseModel):
    median_qty: float
    p95_qty: float
    common_locations: List[str]
    last_supplier_ids: List[str]


class Anomaly(BaseModel):
    code: str
    severity: Literal["LOW", "MEDIUM", "HIGH", "BLOCK"]
    score: int
    message: str


class EnrichedArticle(BaseModel):
    code: str
    description: str
    unit_of_measure: str


class EnrichedSupplier(BaseModel):
    code: str
    business_name: str


class EnrichedContext(BaseModel):
    article: EnrichedArticle
    supplier: EnrichedSupplier


class AnomalyResult(BaseModel):
    action: Literal["ALLOW", "WARN", "BLOCK"]
    score: int
    anomalies: List[Anomaly]
    enriched_context: EnrichedContext


class CheckMovementResponse(BaseModel):
    ok: bool
    movement: TerminalMovement
    result: AnomalyResult


# ---------------------------------------------------------
# Client TeamSystem Smart Services
# ---------------------------------------------------------

async def tse_get(path: str) -> dict:
    url = f"{TSE_BASE_URL}{path}"

    headers = {
        "Authorization": f"Bearer {TSE_TOKEN}",
        "Accept": "application/json"
    }

    async with httpx.AsyncClient(timeout=20) as client:
        response = await client.get(url, headers=headers)

    if response.status_code >= 400:
        raise HTTPException(
            status_code=502,
            detail={
                "message": "Errore chiamata Smart Services TeamSystem",
                "status_code": response.status_code,
                "body": response.text
            }
        )

    return response.json()


async def get_article_from_smart_services(article_code: str) -> SmartArticle:
    """
    Endpoint indicativo.
    Sostituisci il path con quello reale esposto dalla tua OpenAPI TeamSystem.
    """

    if MOCK_SMART_SERVICES:
        return SmartArticle(
            id="ART-00123",
            code=article_code,
            description="Cuscinetto industriale 45mm",
            unit_of_measure="PZ",
            preferred_supplier_ids=["FORN-010", "FORN-045"],
            allowed_supplier_ids=["FORN-010", "FORN-045", "FORN-078"],
            allowed_warehouses=["MAG01"],
            allowed_locations=["A-01-01", "A-01-02", "A-02-01"],
            max_single_movement_qty=500,
            expected_supplier_categories=["meccanica", "ricambi-industriali"]
        )

    path = (
        f"/api/{TSE_PRODUCT}/{TSE_VERSION}/company/{TSE_COMPANY_ID}"
        f"/warehouse-items/by-code/{article_code}"
    )

    data = await tse_get(path)

    return SmartArticle(
        id=data["id"],
        code=data["code"],
        description=data.get("description", ""),
        unit_of_measure=data.get("unitOfMeasure", "PZ"),
        preferred_supplier_ids=data.get("preferredSupplierIds", []),
        allowed_supplier_ids=data.get("allowedSupplierIds", []),
        allowed_warehouses=data.get("allowedWarehouses", []),
        allowed_locations=data.get("allowedLocations", []),
        max_single_movement_qty=data.get("maxSingleMovementQty"),
        expected_supplier_categories=data.get("expectedSupplierCategories", [])
    )


async def get_supplier_from_smart_services(supplier_id: str) -> SmartSupplier:
    """
    Endpoint indicativo.
    Sostituisci il path con quello reale esposto dalla tua OpenAPI TeamSystem.
    """

    if MOCK_SMART_SERVICES:
        return SmartSupplier(
            id=supplier_id,
            code=supplier_id,
            business_name="Forniture Meccaniche Rossi Srl",
            categories=["meccanica", "ricambi-industriali"],
            enabled=True
        )

    path = (
        f"/api/{TSE_PRODUCT}/{TSE_VERSION}/company/{TSE_COMPANY_ID}"
        f"/suppliers/{supplier_id}"
    )

    data = await tse_get(path)

    return SmartSupplier(
        id=data["id"],
        code=data.get("code", supplier_id),
        business_name=data.get("businessName", ""),
        categories=data.get("categories", []),
        enabled=data.get("enabled", True)
    )


# ---------------------------------------------------------
# Storico movimenti
# ---------------------------------------------------------

async def get_historical_profile(
    article_code: str,
    supplier_id: str,
    warehouse: str
) -> HistoricalProfile:
    """
    In produzione qui leggeresti da:
    - database middleware
    - storico movimenti TeamSystem
    - WMS
    - log dei terminali
    - DDT già registrati

    Per ora è un mock.
    """

    return HistoricalProfile(
        median_qty=180,
        p95_qty=420,
        common_locations=["A-01-01", "A-01-02", "A-02-01"],
        last_supplier_ids=["FORN-010", "FORN-045", "FORN-078"]
    )


# ---------------------------------------------------------
# Motore controllo anomalie
# ---------------------------------------------------------

def intersects(a: List[str], b: List[str]) -> bool:
    return any(item in b for item in a)


def evaluate_anomalies(
    movement: TerminalMovement,
    article: SmartArticle,
    supplier: SmartSupplier,
    history: HistoricalProfile
) -> AnomalyResult:
    anomalies: List[Anomaly] = []

    # 1. Quantità formalmente non valida
    if movement.quantity <= 0:
        anomalies.append(
            Anomaly(
                code="INVALID_QTY",
                severity="BLOCK",
                score=100,
                message=f"Quantità non valida: {movement.quantity}."
            )
        )

    # 2. Quantità oltre limite massimo articolo
    if (
        article.max_single_movement_qty is not None
        and movement.quantity > article.max_single_movement_qty
    ):
        anomalies.append(
            Anomaly(
                code="QTY_TOO_HIGH",
                severity="HIGH",
                score=70,
                message=(
                    f"Quantità {movement.quantity} superiore al massimo "
                    f"ammesso per singolo movimento: "
                    f"{article.max_single_movement_qty}."
                )
            )
        )

    # 3. Quantità anomala rispetto allo storico
    if history.p95_qty > 0 and movement.quantity > history.p95_qty * 1.5:
        anomalies.append(
            Anomaly(
                code="QTY_TOO_HIGH_HISTORICAL",
                severity="MEDIUM",
                score=45,
                message=(
                    f"Quantità {movement.quantity} anomala rispetto allo storico. "
                    f"p95={history.p95_qty}, mediana={history.median_qty}."
                )
            )
        )

    # 4. Ubicazione non ammessa da anagrafica articolo
    if article.allowed_locations and movement.location not in article.allowed_locations:
        anomalies.append(
            Anomaly(
                code="LOCATION_NOT_ALLOWED",
                severity="HIGH",
                score=65,
                message=(
                    f"Ubicazione {movement.location} non presente tra quelle "
                    f"ammesse per l'articolo {article.code}."
                )
            )
        )

    # 5. Ubicazione insolita rispetto allo storico
    if history.common_locations and movement.location not in history.common_locations:
        anomalies.append(
            Anomaly(
                code="LOCATION_UNUSUAL",
                severity="MEDIUM",
                score=35,
                message=(
                    f"Ubicazione {movement.location} insolita. "
                    f"Ubicazioni abituali: {', '.join(history.common_locations)}."
                )
            )
        )

    # 6. Fornitore disabilitato
    if not supplier.enabled:
        anomalies.append(
            Anomaly(
                code="SUPPLIER_DISABLED",
                severity="BLOCK",
                score=100,
                message=(
                    f"Fornitore {supplier.code} - "
                    f"{supplier.business_name} disabilitato."
                )
            )
        )

    # 7. Fornitore non previsto per articolo
    allowed_supplier_ids = (
        article.allowed_supplier_ids
        or article.preferred_supplier_ids
    )

    if allowed_supplier_ids and supplier.id not in allowed_supplier_ids:
        anomalies.append(
            Anomaly(
                code="SUPPLIER_NOT_ALLOWED",
                severity="HIGH",
                score=75,
                message=(
                    f"Il fornitore {supplier.code} non risulta tra quelli "
                    f"ammessi per l'articolo {article.code}."
                )
            )
        )

    # 8. Categoria fornitore non coerente con articolo
    if (
        article.expected_supplier_categories
        and supplier.categories
        and not intersects(article.expected_supplier_categories, supplier.categories)
    ):
        anomalies.append(
            Anomaly(
                code="SUPPLIER_CATEGORY_MISMATCH",
                severity="MEDIUM",
                score=40,
                message=(
                    "Categoria fornitore non coerente. "
                    f"Attese: {', '.join(article.expected_supplier_categories)}. "
                    f"Fornitore: {', '.join(supplier.categories)}."
                )
            )
        )

    total_score = min(100, sum(a.score for a in anomalies))

    has_block = any(a.severity == "BLOCK" for a in anomalies)
    has_high = any(a.severity == "HIGH" for a in anomalies)

    if has_block or total_score >= 90:
        action = "BLOCK"
    elif has_high or total_score >= 40:
        action = "WARN"
    else:
        action = "ALLOW"

    return AnomalyResult(
        action=action,
        score=total_score,
        anomalies=anomalies,
        enriched_context=EnrichedContext(
            article=EnrichedArticle(
                code=article.code,
                description=article.description,
                unit_of_measure=article.unit_of_measure
            ),
            supplier=EnrichedSupplier(
                code=supplier.code,
                business_name=supplier.business_name
            )
        )
    )


# ---------------------------------------------------------
# Endpoint chiamato dal terminale
# ---------------------------------------------------------

@app.post("/api/terminal/check-movement", response_model=CheckMovementResponse)
async def check_movement(movement: TerminalMovement):
    article = await get_article_from_smart_services(movement.article_code)
    supplier = await get_supplier_from_smart_services(movement.supplier_id)

    history = await get_historical_profile(
        article_code=movement.article_code,
        supplier_id=movement.supplier_id,
        warehouse=movement.warehouse
    )

    result = evaluate_anomalies(
        movement=movement,
        article=article,
        supplier=supplier,
        history=history
    )

    return CheckMovementResponse(
        ok=True,
        movement=movement,
        result=result
    )


# ---------------------------------------------------------
# Endpoint health check
# ---------------------------------------------------------

@app.get("/health")
async def health():
    return {
        "ok": True,
        "mock_smart_services": MOCK_SMART_SERVICES
    }