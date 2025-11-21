# main.py
from fastapi import FastAPI, Request, HTTPException
from fastapi.responses import HTMLResponse
from pydantic import BaseModel, Field
from typing import List, Dict, Union, Any, Optional
import uuid
from fastapi.middleware.cors import CORSMiddleware

from process_simulator import *


# --- 1. 定义所有数据模型 ---

# CPU调度模型
class Process(BaseModel): id: str; arrivalTime: int; burstTime: int


class ProcessWithPriority(Process): priority: int


class SchedulingRequest(BaseModel):
    algorithm: str
    processes: List[Union[ProcessWithPriority, Process]]
    time_quantum: Optional[int] = None
    preemptive: Optional[bool] = False


class Metrics(BaseModel): averageTurnaroundTime: float; averageWaitingTime: float


class SchedulingResponse(BaseModel): ganttChartLog: List[str]; metrics: Metrics; visualizationUrl: str


# 页面置换模型
class PageReplacementRequest(BaseModel): algorithm: str; page_reference_string: List[int]; frame_count: int


class PageReplacementResponse(BaseModel): log: List[Dict[str, Any]]; total_page_faults: int; visualizationUrl: str


# 磁盘调度模型
class DiskSchedulingRequest(BaseModel): algorithm: str; start_position: int; requests: List[int]; disk_size: Optional[
    int] = 200; direction: Optional[str] = "right"


class DiskSchedulingResponse(BaseModel): log: List[str]; total_movement: int; visualizationUrl: str


# 内存分配模型
class MemoryBlock(BaseModel): size: int


class AllocationRequest(BaseModel): id: str; size: Optional[int] = None; type: str


class MemoryAllocationRequest(BaseModel): algorithm: str; memory_blocks: List[MemoryBlock]; requests: List[
    AllocationRequest]


class MemoryAllocationResponse(BaseModel): log: List[Dict[str, Any]]; visualizationUrl: str


# --- 2. 创建 FastAPI 应用 ---
app = FastAPI(title="操作系统全能模拟器 API", version="3.0.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # 允许任何来源访问 (为了演示方便，生产环境通常指定域名)
    allow_credentials=True,
    allow_methods=["*"],  # 允许 POST, GET 等所有方法
    allow_headers=["*"],  # 允许所有请求头
)
# --- 3. 内存数据库 ---
simulation_results_db: Dict[str, dict] = {}


# --- 4. HTML 页面服务路由 ---
@app.get("/show_gantt_chart", response_class=HTMLResponse)
async def show_gantt_page(): return HTMLResponse(content=open("gantt_chart.html", "r", encoding="utf-8").read())


@app.get("/show_page_replacement", response_class=HTMLResponse)
async def show_page_replacement_page(): return HTMLResponse(
    content=open("page_replacement.html", "r", encoding="utf-8").read())


@app.get("/show_disk_scheduling", response_class=HTMLResponse)
async def show_disk_scheduling_page(): return HTMLResponse(
    content=open("disk_scheduling.html", "r", encoding="utf-8").read())


@app.get("/show_memory_allocation", response_class=HTMLResponse)
async def show_memory_allocation_page(): return HTMLResponse(
    content=open("memory_allocation.html", "r", encoding="utf-8").read())


# --- 5. 数据服务路由 ---
@app.get("/results/{result_id}")
async def get_simulation_result(result_id: str):
    result = simulation_results_db.get(result_id)
    if not result: raise HTTPException(status_code=404, detail="Result not found")
    return result


# --- 6. API 端点 ---
@app.post("/api/simulate/scheduling", response_model=SchedulingResponse)
def simulate_scheduling(req: SchedulingRequest, http_request: Request):
    algo = req.algorithm.upper()
    processes_dict = [p.dict() for p in req.processes]

    if algo == 'FCFS':
        result = fcfs_scheduler(processes_dict)
    elif algo == 'SJF':
        result = sjf_scheduler(processes_dict)
    elif algo == 'SRTF':
        result = srtf_scheduler(processes_dict)
    elif algo == 'PRIORITY':
        result = priority_scheduler(processes_dict, req.preemptive)
    elif algo == 'RR':
        if not req.time_quantum: raise HTTPException(status_code=400,
                                                     detail="Round Robin algorithm requires a 'time_quantum'")
        result = round_robin_scheduler(processes_dict, req.time_quantum)
    else:
        raise HTTPException(status_code=400, detail=f"Algorithm {req.algorithm} not supported")

    result_id = str(uuid.uuid4())
    simulation_results_db[result_id] = result
    base_url = str(http_request.base_url).rstrip('/')
    visualization_url = f"{base_url}/show_gantt_chart?id={result_id}"
    return {**result, "visualizationUrl": visualization_url}


@app.post("/api/simulate/page_replacement", response_model=PageReplacementResponse)
def simulate_page_replacement(req: PageReplacementRequest, http_request: Request):
    result = run_page_replacement(req.page_reference_string, req.frame_count, req.algorithm.upper())
    result_id = str(uuid.uuid4())
    simulation_results_db[result_id] = result
    base_url = str(http_request.base_url).rstrip('/')
    visualization_url = f"{base_url}/show_page_replacement?id={result_id}"
    return {**result, "visualizationUrl": visualization_url}


@app.post("/api/simulate/disk_scheduling", response_model=DiskSchedulingResponse)
def simulate_disk_scheduling(req: DiskSchedulingRequest, http_request: Request):
    result = run_disk_scheduling(req.start_position, req.requests, req.algorithm.upper(), req.disk_size, req.direction)

    result_id = str(uuid.uuid4())
    simulation_results_db[result_id] = result  # 仍然存储完整的结果供前端使用

    base_url = str(http_request.base_url).rstrip('/')
    visualization_url = f"{base_url}/show_disk_scheduling?id={result_id}"

    # --- 关键修改在这里 ---
    # 手动构建符合 DiskSchedulingResponse 模型的字典，确保类型正确
    response_data = {
        "log": [str(item) for item in result.get("log", [])],  # 确保log列表中的所有元素都是字符串
        "total_movement": int(result.get("total_movement", 0)),  # 确保是整数
        "visualizationUrl": visualization_url
    }

    return response_data


@app.post("/api/simulate/memory_allocation", response_model=MemoryAllocationResponse)
def simulate_memory_allocation(req: MemoryAllocationRequest, http_request: Request):
    result = run_memory_allocation([b.dict() for b in req.memory_blocks], [r.dict() for r in req.requests],
                                   req.algorithm)
    result_id = str(uuid.uuid4())
    simulation_results_db[result_id] = result
    base_url = str(http_request.base_url).rstrip('/')
    visualization_url = f"{base_url}/show_memory_allocation?id={result_id}"
    return {**result, "visualizationUrl": visualization_url}