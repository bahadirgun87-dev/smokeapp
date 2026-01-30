from pydantic import BaseModel, ConfigDict
from typing import List, Optional
from datetime import datetime

class SiteBase(BaseModel):
    url: str
    name: Optional[str] = None

class SiteCreate(SiteBase):
    pass

class Site(SiteBase):
    id: str  # Changed from UUID to str
    created_at: datetime
    model_config = ConfigDict(from_attributes=True)

class TestScenarioBase(BaseModel):
    action_type: str
    selector: Optional[str] = None
    value: Optional[str] = None
    step_order: int
    is_active: bool = True

class TestScenarioCreate(TestScenarioBase):
    site_id: str  # Changed from UUID to str

class TestScenario(TestScenarioBase):
    id: str  # Changed from UUID to str
    site_id: str  # Changed from UUID to str
    created_at: datetime
    model_config = ConfigDict(from_attributes=True)

class TestResult(BaseModel):
    success: bool
    message: str
    error: Optional[str] = None
