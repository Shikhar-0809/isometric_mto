from typing import List, Literal, Optional

from pydantic import BaseModel


class DrawingMeta(BaseModel):
    drawing_no: str
    revision: str
    line_number: str
    nps: str
    material_class: str
    service: str


class MTOItem(BaseModel):
    item_no: int
    category: Literal["PIPE", "FITTING", "FLANGE", "VALVE", "GASKET", "BOLT", "SUPPORT"]
    description: str
    size_nps: str
    schedule_rating: str
    material_spec: str
    end_type: Literal["BW", "SW", "THD", "FLGD", ""]
    quantity: float
    unit: Literal["M", "EA", "SET"]
    length_m: Optional[float] = None
    confidence: Optional[float] = None
    remarks: str = ""


class MTOSummary(BaseModel):
    total_pipe_length_m: float
    fittings: int
    flanges: int
    valves: int
    gaskets: int
    bolt_sets: int
    field_welds: int


class MTOResponse(BaseModel):
    drawing_meta: DrawingMeta
    items: List[MTOItem]
    summary: MTOSummary
    is_mock: bool = False
    processing_time_s: float
    export_id: str
    provider: str = "mock"
