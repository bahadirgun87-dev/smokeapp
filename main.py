from fastapi import FastAPI, HTTPException, Request, Form, status
from fastapi.responses import HTMLResponse, RedirectResponse, PlainTextResponse
from fastapi.templating import Jinja2Templates
from starlette.exceptions import HTTPException as StarletteHTTPException
from typing import List, Optional
from uuid import UUID
from contextlib import asynccontextmanager
import logging
import traceback
import os

import models
import database
import runner

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

supabase = None

@asynccontextmanager
async def lifespan(app: FastAPI):
    global supabase
    try:
        supabase = await database.get_supabase_async_client()
        if not supabase:
            logger.warning("Supabase client not initialized. Credentials missing.")
        else:
            logger.info("Supabase client initialized.")
    except Exception as e:
        logger.error(f"Error initializing Supabase: {e}")
    yield

app = FastAPI(title="Playwright Smoke Test Engine", lifespan=lifespan)

# Use absolute path for templates to be safe
template_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "templates")
templates = Jinja2Templates(directory=template_dir)

def render_error(request: Request, message: str, error: str = None, status_code: int = 500):
    logger.info(f"render_error called with: {message} | {error}")
    context = {
        "request": request,
        "result": {
            "success": False,
            "message": message,
            "error": error
        }
    }
    try:
        return templates.TemplateResponse(
            request=request,
            name="test_result.html",
            context=context,
            status_code=status_code
        )
    except Exception as e:
        logger.error(f"FAIL in TemplateResponse: {e}\n{traceback.format_exc()}")
        return PlainTextResponse(f"ERROR: {message}\nDETAIL: {error}\nTEMPLATE ERROR: {e}", status_code=500)

@app.exception_handler(StarletteHTTPException)
async def http_exception_handler(request: Request, exc: StarletteHTTPException):
    return render_error(request, str(exc.detail), f"Status {exc.status_code}", status_code=exc.status_code)

@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    logger.error(f"GLOBAL EXCEPTION: {exc}\n{traceback.format_exc()}")
    return render_error(request, "Unexpected Error", str(exc), status_code=500)

def check_db():
    if supabase is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database not configured."
        )

# --- API Endpoints ---

@app.get("/api/sites", response_model=List[models.Site])
async def get_sites():
    check_db()
    try:
        response = await supabase.table("sites").select("*").execute()
        return response.data
    except Exception as e:
        logger.error(f"DB Error get_sites: {e}")
        detail = str(e)
        if "PGRST204" in detail:
            detail = "Database schema mismatch: 'name' column missing or schema cache out of date. Please run schema.sql in Supabase and reload PostgREST config."
        raise HTTPException(status_code=500, detail=detail)

@app.post("/api/sites", response_model=models.Site)
async def create_site(site: models.SiteCreate):
    check_db()
    try:
        response = await supabase.table("sites").insert(site.model_dump(mode='json')).execute()
        if not response.data:
            raise HTTPException(status_code=400, detail="Failed to create site")
        return response.data[0]
    except Exception as e:
        logger.error(f"DB Error create_site: {e}")
        detail = str(e)
        if "PGRST204" in detail:
            detail = "Database schema mismatch: 'name' column missing or schema cache out of date. Please run schema.sql in Supabase and reload PostgREST config."
        raise HTTPException(status_code=500, detail=detail)

@app.get("/api/scenarios/{site_url:path}", response_model=List[models.TestScenario])
async def get_active_scenarios_by_url(site_url: str):
    check_db()
    try:
        site_res = await supabase.table("sites").select("id").eq("url", site_url).execute()
        if not site_res.data:
            raise HTTPException(status_code=404, detail="Site not found")

        site_id = str(site_res.data[0]["id"])
        scenarios_res = await supabase.table("test_scenarios")\
            .select("*")\
            .eq("site_id", site_id)\
            .eq("is_active", True)\
            .order("step_order")\
            .execute()

        return scenarios_res.data
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"DB Error get_scenarios: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/scenarios", response_model=models.TestScenario)
async def create_scenario(scenario: models.TestScenarioCreate):
    check_db()
    try:
        response = await supabase.table("test_scenarios").insert(scenario.model_dump(mode='json')).execute()
        if not response.data:
            raise HTTPException(status_code=400, detail="Failed to create scenario")
        return response.data[0]
    except Exception as e:
        logger.error(f"DB Error create_scenario: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.delete("/api/scenarios/{scenario_id}")
async def delete_scenario(scenario_id: UUID):
    check_db()
    try:
        await supabase.table("test_scenarios").delete().eq("id", str(scenario_id)).execute()
        return {"status": "success"}
    except Exception as e:
        logger.error(f"DB Error delete_scenario: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/run-test/{site_id}", response_model=models.TestResult)
async def trigger_test(site_id: UUID):
    check_db()
    try:
        scenarios_res = await supabase.table("test_scenarios")\
            .select("*")\
            .eq("site_id", str(site_id))\
            .eq("is_active", True)\
            .order("step_order")\
            .execute()

        if not scenarios_res.data:
            return models.TestResult(success=False, message="No active scenarios found.")

        result = await runner.run_scenario(scenarios_res.data)
        return models.TestResult(**result)
    except Exception as e:
        logger.error(f"Error trigger_test: {e}")
        return models.TestResult(success=False, message="Error", error=str(e))

# --- Dashboard Routes ---

@app.get("/dashboard", response_class=HTMLResponse)
async def dashboard_index(request: Request):
    if supabase is None:
        return render_error(request, "Database not configured.", status_code=200)
    try:
        sites = await get_sites()
        return templates.TemplateResponse(request=request, name="index.html", context={"sites": sites})
    except Exception as e:
        return await global_exception_handler(request, e)

@app.post("/dashboard/sites")
async def dashboard_add_site(request: Request, name: str = Form(...), url: str = Form(...)):
    check_db()
    try:
        site_data = models.SiteCreate(name=name, url=url)
        await create_site(site_data)
        return RedirectResponse(url="/dashboard", status_code=303)
    except Exception as e:
        return await global_exception_handler(request, e)

@app.get("/dashboard/sites/{site_id}", response_class=HTMLResponse)
async def dashboard_site_detail(request: Request, site_id: UUID):
    check_db()
    try:
        site_res = await supabase.table("sites").select("*").eq("id", str(site_id)).execute()
        if not site_res.data:
            raise HTTPException(status_code=404, detail="Site not found")

        scenarios_res = await supabase.table("test_scenarios")\
            .select("*")\
            .eq("site_id", str(site_id))\
            .order("step_order")\
            .execute()

        return templates.TemplateResponse(
            request=request,
            name="site_detail.html",
            context={
                "site": site_res.data[0],
                "scenarios": scenarios_res.data
            }
        )
    except Exception as e:
        return await global_exception_handler(request, e)

@app.post("/dashboard/scenarios")
async def dashboard_add_scenario(
    request: Request,
    site_id: UUID = Form(...),
    action_type: str = Form(...),
    selector: str = Form(None),
    value: str = Form(None),
    step_order: int = Form(...)
):
    check_db()
    try:
        scenario_data = models.TestScenarioCreate(
            site_id=site_id,
            action_type=action_type,
            selector=selector,
            value=value,
            step_order=step_order
        )
        await create_scenario(scenario_data)
        return RedirectResponse(url=f"/dashboard/sites/{site_id}", status_code=303)
    except Exception as e:
        return await global_exception_handler(request, e)

@app.post("/dashboard/scenarios/delete/{scenario_id}")
async def dashboard_delete_scenario(request: Request, scenario_id: UUID, site_id: UUID = Form(...)):
    check_db()
    try:
        await delete_scenario(scenario_id)
        return RedirectResponse(url=f"/dashboard/sites/{site_id}", status_code=303)
    except Exception as e:
        return await global_exception_handler(request, e)

@app.post("/dashboard/run/{site_id}", response_class=HTMLResponse)
async def dashboard_run_test(request: Request, site_id: UUID):
    check_db()
    try:
        result = await trigger_test(site_id)
        result_data = result.model_dump(mode='json') if hasattr(result, 'model_dump') else result
        return templates.TemplateResponse(
            request=request,
            name="test_result.html",
            context={"result": result_data}
        )
    except Exception as e:
        return await global_exception_handler(request, e)

@app.get("/", response_class=RedirectResponse)
async def root():
    return RedirectResponse(url="/dashboard")
