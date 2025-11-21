# simulator.py
import collections
import sys


# ==============================================================================
# 第 1 部分: CPU 调度算法
# ==============================================================================

def fcfs_scheduler(processes: list[dict]):
    sorted_processes = sorted(processes, key=lambda p: p['arrivalTime'])
    gantt_chart_log = []
    gantt_chart_data = []
    completed_processes = []
    current_time = 0

    for process in sorted_processes:
        if process['arrivalTime'] > current_time:
            idle_start = current_time
            current_time = process['arrivalTime']
            gantt_chart_data.append({"process_id": "CPU 空闲", "start_time": idle_start, "end_time": current_time})

        start_time = current_time
        completion_time = start_time + process['burstTime']
        turnaround_time = completion_time - process['arrivalTime']
        waiting_time = start_time - process['arrivalTime']
        current_time = completion_time

        process.update({
            'completionTime': completion_time,
            'turnaroundTime': turnaround_time,
            'waitingTime': waiting_time
        })
        completed_processes.append(process)

        gantt_chart_log.append(f"时刻 {start_time}: 进程 {process['id']} 开始运行, 于时刻 {completion_time} 结束。")
        gantt_chart_data.append({"process_id": process['id'], "start_time": start_time, "end_time": completion_time})

    num_processes = len(completed_processes)
    metrics = {
        'averageTurnaroundTime': round(sum(p['turnaroundTime'] for p in completed_processes) / num_processes,
                                       2) if num_processes > 0 else 0,
        'averageWaitingTime': round(sum(p['waitingTime'] for p in completed_processes) / num_processes,
                                    2) if num_processes > 0 else 0
    }

    return {"ganttChartLog": gantt_chart_log, "metrics": metrics, "ganttChartData": gantt_chart_data,
            "completedProcesses": completed_processes}


def sjf_scheduler(processes: list[dict]):
    gantt_chart_log, gantt_chart_data, completed_processes = [], [], []
    if not processes: return {"ganttChartLog": [], "metrics": {}, "ganttChartData": [], "completedProcesses": []}

    process_queue = sorted(processes, key=lambda p: p['arrivalTime'])
    ready_queue = []
    current_time = 0

    while process_queue or ready_queue:
        while process_queue and process_queue[0]['arrivalTime'] <= current_time:
            ready_queue.append(process_queue.pop(0))

        if not ready_queue:
            if process_queue:
                idle_start = current_time
                current_time = process_queue[0]['arrivalTime']
                gantt_chart_data.append({"process_id": "CPU 空闲", "start_time": idle_start, "end_time": current_time})
            else:
                break
            continue

        ready_queue.sort(key=lambda p: p['burstTime'])
        current_process = ready_queue.pop(0)

        start_time = current_time
        completion_time = start_time + current_process['burstTime']
        current_time = completion_time

        gantt_chart_data.append(
            {"process_id": current_process['id'], "start_time": start_time, "end_time": completion_time})
        gantt_chart_log.append(f"时刻 {start_time}: 进程 {current_process['id']} 开始运行。")

        process_info = {**current_process, 'completionTime': completion_time,
                        'turnaroundTime': completion_time - current_process['arrivalTime'],
                        'waitingTime': start_time - current_process['arrivalTime']}
        completed_processes.append(process_info)
        gantt_chart_log.append(f"时刻 {completion_time}: 进程 {current_process['id']} 运行结束。")

    num_processes = len(completed_processes)
    metrics = {
        'averageTurnaroundTime': round(sum(p['turnaroundTime'] for p in completed_processes) / num_processes,
                                       2) if num_processes > 0 else 0,
        'averageWaitingTime': round(sum(p['waitingTime'] for p in completed_processes) / num_processes,
                                    2) if num_processes > 0 else 0
    }

    return {"ganttChartLog": gantt_chart_log, "metrics": metrics, "ganttChartData": gantt_chart_data,
            "completedProcesses": completed_processes}


def priority_scheduler(processes: list[dict], preemptive: bool):
    gantt_chart_log, gantt_chart_data, completed_processes = [], [], []
    if not processes: return {"ganttChartLog": [], "metrics": {}, "ganttChartData": [], "completedProcesses": []}

    process_queue = sorted(processes, key=lambda p: p['arrivalTime'])
    ready_queue = []
    current_time = 0
    remaining_burst_time = {p['id']: p['burstTime'] for p in processes}
    current_process = None

    while process_queue or ready_queue or current_process:
        while process_queue and process_queue[0]['arrivalTime'] <= current_time:
            ready_queue.append(process_queue.pop(0))

        if current_process:
            ready_queue.append(current_process)
            current_process = None

        if not ready_queue:
            if process_queue:
                idle_start = current_time
                current_time = process_queue[0]['arrivalTime']
                if idle_start < current_time:
                    gantt_chart_data.append(
                        {"process_id": "CPU 空闲", "start_time": idle_start, "end_time": current_time})
            else:
                break
            continue

        ready_queue.sort(key=lambda p: p['priority'])
        next_process = ready_queue.pop(0)

        start_time = current_time

        if not preemptive:
            exec_time = remaining_burst_time[next_process['id']]
        else:
            exec_time = 1

        if (gantt_chart_data and gantt_chart_data[-1]['process_id'] == next_process['id']):
            gantt_chart_data[-1]['end_time'] += exec_time
        else:
            gantt_chart_data.append(
                {"process_id": next_process['id'], "start_time": start_time, "end_time": start_time + exec_time})

        remaining_burst_time[next_process['id']] -= exec_time
        current_time += exec_time

        if remaining_burst_time[next_process['id']] == 0:
            original_process = next(p for p in processes if p['id'] == next_process['id'])
            completed_info = {
                **original_process,
                'completionTime': current_time,
                'turnaroundTime': current_time - original_process['arrivalTime'],
                'waitingTime': (current_time - original_process['arrivalTime']) - original_process['burstTime']
            }
            completed_processes.append(completed_info)
        else:
            current_process = next_process

    num_processes = len(completed_processes)
    metrics = {'averageTurnaroundTime': round(sum(p['turnaroundTime'] for p in completed_processes) / num_processes,
                                              2) if num_processes > 0 else 0,
               'averageWaitingTime': round(sum(p['waitingTime'] for p in completed_processes) / num_processes,
                                           2) if num_processes > 0 else 0}
    return {"ganttChartLog": ["抢占式算法日志过于复杂，请参考可视化甘特图。"], "metrics": metrics,
            "ganttChartData": gantt_chart_data, "completedProcesses": completed_processes}


def srtf_scheduler(processes: list[dict]):
    gantt_chart_log, gantt_chart_data, completed_processes = [], [], []
    if not processes: return {"ganttChartLog": [], "metrics": {}, "ganttChartData": [], "completedProcesses": []}

    process_queue = sorted(processes, key=lambda p: p['arrivalTime'])
    ready_queue = []
    current_time = 0
    remaining_burst_time = {p['id']: p['burstTime'] for p in processes}
    current_process = None

    while process_queue or ready_queue or current_process:
        while process_queue and process_queue[0]['arrivalTime'] <= current_time:
            ready_queue.append(process_queue.pop(0))

        if current_process:
            ready_queue.append(current_process)
            current_process = None

        if not ready_queue:
            if process_queue:
                idle_start = current_time
                current_time = process_queue[0]['arrivalTime']
                if idle_start < current_time:
                    gantt_chart_data.append(
                        {"process_id": "CPU 空闲", "start_time": idle_start, "end_time": current_time})
            else:
                break
            continue

        ready_queue.sort(key=lambda p: remaining_burst_time[p['id']])
        next_process = ready_queue.pop(0)

        start_time = current_time
        exec_time = 1

        if (gantt_chart_data and gantt_chart_data[-1]['process_id'] == next_process['id']):
            gantt_chart_data[-1]['end_time'] += exec_time
        else:
            gantt_chart_data.append(
                {"process_id": next_process['id'], "start_time": start_time, "end_time": start_time + exec_time})

        remaining_burst_time[next_process['id']] -= exec_time
        current_time += exec_time

        if remaining_burst_time[next_process['id']] == 0:
            original_process = next(p for p in processes if p['id'] == next_process['id'])
            completed_info = {
                **original_process,
                'completionTime': current_time,
                'turnaroundTime': current_time - original_process['arrivalTime'],
                'waitingTime': (current_time - original_process['arrivalTime']) - original_process['burstTime']
            }
            completed_processes.append(completed_info)
        else:
            current_process = next_process

    num_processes = len(completed_processes)
    metrics = {'averageTurnaroundTime': round(sum(p['turnaroundTime'] for p in completed_processes) / num_processes,
                                              2) if num_processes > 0 else 0,
               'averageWaitingTime': round(sum(p['waitingTime'] for p in completed_processes) / num_processes,
                                           2) if num_processes > 0 else 0}
    return {"ganttChartLog": ["抢占式算法日志过于复杂，请参考可视化甘特图。"], "metrics": metrics,
            "ganttChartData": gantt_chart_data, "completedProcesses": completed_processes}


def round_robin_scheduler(processes: list[dict], time_quantum: int):
    gantt_chart_log, gantt_chart_data, completed_processes = [], [], []
    current_time = 0

    ready_queue = collections.deque()
    process_queue = collections.deque(sorted(processes, key=lambda p: p['arrivalTime']))

    remaining_burst_time = {p['id']: p['burstTime'] for p in processes}

    while process_queue or ready_queue:
        while process_queue and process_queue[0]['arrivalTime'] <= current_time:
            ready_queue.append(process_queue.popleft())

        if not ready_queue:
            if process_queue:
                idle_start_time = current_time
                current_time = process_queue[0]['arrivalTime']
                if idle_start_time < current_time:
                    gantt_chart_data.append(
                        {"process_id": "CPU 空闲", "start_time": idle_start_time, "end_time": current_time})
            else:
                break
            continue

        process = ready_queue.popleft()
        start_time = current_time

        exec_time = min(time_quantum, remaining_burst_time[process['id']])
        current_time += exec_time
        remaining_burst_time[process['id']] -= exec_time

        gantt_chart_data.append({"process_id": process['id'], "start_time": start_time, "end_time": current_time})
        gantt_chart_log.append(f"时刻 {start_time}: 进程 {process['id']} 运行 {exec_time} 个时间单位。")

        while process_queue and process_queue[0]['arrivalTime'] <= current_time:
            ready_queue.append(process_queue.popleft())

        if remaining_burst_time[process['id']] > 0:
            ready_queue.append(process)
        else:
            gantt_chart_log.append(f"时刻 {current_time}: 进程 {process['id']} 运行结束。")
            process.update({
                'completionTime': current_time,
                'turnaroundTime': current_time - process['arrivalTime'],
                'waitingTime': (current_time - process['arrivalTime']) - process['burstTime']
            })
            completed_processes.append(process)

    num_processes = len(completed_processes)
    metrics = {
        'averageTurnaroundTime': round(sum(p['turnaroundTime'] for p in completed_processes) / num_processes,
                                       2) if num_processes > 0 else 0,
        'averageWaitingTime': round(sum(p['waitingTime'] for p in completed_processes) / num_processes,
                                    2) if num_processes > 0 else 0
    }

    return {"ganttChartLog": gantt_chart_log, "metrics": metrics, "ganttChartData": gantt_chart_data,
            "completedProcesses": completed_processes}


# ==============================================================================
# 第 2 部分: 页面置换算法
# ==============================================================================
def run_page_replacement(pages: list[int], frame_count: int, algorithm: str):
    log, frames, page_faults = [], [], 0
    lru_stack = []

    for i, page in enumerate(pages):
        step_log = {"page": page, "frames_before": list(frames)}

        if page in frames:
            step_log["status"] = "命中 (Hit)"
            if algorithm == 'LRU':
                lru_stack.remove(page)
                lru_stack.append(page)
        else:
            page_faults += 1
            step_log["status"] = "缺页 (Fault)"
            if len(frames) < frame_count:
                frames.append(page)
                if algorithm == 'LRU': lru_stack.append(page)
                step_log["action"] = f"页面 {page} 装入空闲帧。"
            else:
                if algorithm == 'FIFO':
                    replaced_page = frames.pop(0)
                    frames.append(page)
                    step_log["action"] = f"页面 {replaced_page} (最早进入) 被换出, 页面 {page} 装入。"
                elif algorithm == 'LRU':
                    replaced_page = lru_stack.pop(0)
                    frames.remove(replaced_page)
                    frames.append(page)
                    lru_stack.append(page)
                    step_log["action"] = f"页面 {replaced_page} (最近最少使用) 被换出, 页面 {page} 装入。"
                elif algorithm == 'OPT':
                    future_pages = pages[i + 1:]
                    page_to_replace, farthest_use_index = -1, -1
                    for frame_page in frames:
                        if frame_page not in future_pages:
                            page_to_replace = frame_page
                            break
                        else:
                            next_use_index = future_pages.index(frame_page)
                            if next_use_index > farthest_use_index:
                                farthest_use_index = next_use_index
                                page_to_replace = frame_page
                    frames[frames.index(page_to_replace)] = page
                    step_log["action"] = f"页面 {page_to_replace} (未来最远使用) 被换出, 页面 {page} 装入。"

        step_log["frames_after"] = list(frames)
        log.append(step_log)

    return {"log": log, "total_page_faults": page_faults}


# ==============================================================================
# 第 3 部分: 磁盘调度算法
# ==============================================================================
def run_disk_scheduling(start_pos: int, requests: list[int], algorithm: str, disk_size: int = 200,
                        direction: str = "right"):
    log, seek_sequence, total_movement = [], [start_pos], 0
    requests_copy = sorted(list(set(requests)))
    current_pos = start_pos

    if algorithm == 'FCFS':
        for req in requests:
            total_movement += abs(req - current_pos)
            current_pos = req
            seek_sequence.append(req)

    elif algorithm == 'SSTF':
        temp_requests = list(requests_copy)
        while temp_requests:
            closest_req = min(temp_requests, key=lambda req: abs(req - current_pos))
            total_movement += abs(closest_req - current_pos)
            current_pos = closest_req
            seek_sequence.append(closest_req)
            temp_requests.remove(closest_req)

    elif algorithm in ['SCAN', 'C-SCAN', 'LOOK', 'C-LOOK']:
        left = sorted([r for r in requests_copy if r < current_pos], reverse=True)
        right = sorted([r for r in requests_copy if r >= current_pos])

        if direction == "right":
            scan_order = [right, left]
        else:  # left
            scan_order = [left, right]

        for i, part in enumerate(scan_order):
            for req in part:
                total_movement += abs(req - current_pos)
                current_pos = req
                seek_sequence.append(req)

            # After finishing one direction
            if i == 0 and len(part) > 0:  # Only if we actually moved in the first direction
                if algorithm == 'SCAN':
                    endpoint = disk_size - 1 if direction == "right" else 0
                    if current_pos != endpoint:
                        total_movement += abs(endpoint - current_pos)
                        current_pos = endpoint
                        seek_sequence.append(endpoint)
                elif algorithm == 'C-SCAN':
                    endpoint = disk_size - 1 if direction == "right" else 0
                    if current_pos != endpoint:
                        total_movement += abs(endpoint - current_pos)
                        seek_sequence.append(endpoint)

                    other_endpoint = 0 if direction == "right" else disk_size - 1
                    if len(scan_order[1]) > 0:  # If there's anything in the other direction
                        total_movement += abs(other_endpoint - current_pos)
                        current_pos = other_endpoint
                        seek_sequence.append(current_pos)

    log.append(f"寻道序列: {' -> '.join(map(str, seek_sequence))}")
    log.append(f"总寻道距离: {total_movement}")
    return {"log": log, "seek_sequence": seek_sequence, "total_movement": total_movement}


# ==============================================================================
# 第 4 部分: 连续内存分配算法
# ==============================================================================
def run_memory_allocation(memory_blocks: list[dict], requests: list[dict], algorithm: str):
    log = []
    # Deep copy to avoid modifying original list across calls
    memory_state = [dict(block, original_index=i, id=f'空闲区{i}') for i, block in enumerate(memory_blocks)]

    def get_current_state():
        return [dict(b) for b in memory_state]

    log.append({"step_info": "初始内存状态", "memory_state": get_current_state(), "success": True})

    for req in requests:
        req_id, req_size, req_type = req.get('id'), req.get('size'), req.get('type')

        if req_type == 'alloc':
            allocated = False
            target_index = -1

            if algorithm == 'First Fit':
                for i, block in enumerate(memory_state):
                    if block.get('status', 'free') == 'free' and block['size'] >= req_size:
                        target_index = i
                        break

            elif algorithm == 'Best Fit':
                best_fit_index, min_diff = -1, sys.maxsize
                for i, block in enumerate(memory_state):
                    if block.get('status', 'free') == 'free' and block['size'] >= req_size:
                        diff = block['size'] - req_size
                        if diff < min_diff:
                            min_diff = diff
                            best_fit_index = i
                target_index = best_fit_index

            elif algorithm == 'Worst Fit':
                worst_fit_index, max_diff = -1, -1
                for i, block in enumerate(memory_state):
                    if block.get('status', 'free') == 'free' and block['size'] >= req_size:
                        diff = block['size'] - req_size
                        if diff > max_diff:
                            max_diff = diff
                            worst_fit_index = i
                target_index = worst_fit_index

            if target_index != -1:
                block = memory_state[target_index]
                allocated = True
                if block['size'] > req_size:
                    remaining_size = block['size'] - req_size
                    block['size'] = req_size
                    memory_state.insert(target_index + 1, {'size': remaining_size, 'status': 'free', 'id': block['id'],
                                                           'original_index': block['original_index']})
                block['status'] = f"Occupied by {req_id}"
                block['id'] = req_id

            log.append({"step_info": f"请求为进程 {req_id} 分配 {req_size}KB", "memory_state": get_current_state(),
                        "success": allocated})

        elif req_type == 'free':
            freed = False
            for i, block in enumerate(memory_state):
                if block.get('id') == req_id:
                    block['status'] = 'free'
                    block['id'] = f"空闲区{block['original_index']}"
                    freed = True
                    # Merge with next block if free
                    if i + 1 < len(memory_state) and memory_state[i + 1].get('status', 'free') == 'free':
                        block['size'] += memory_state[i + 1]['size']
                        memory_state.pop(i + 1)
                    # Merge with previous block if free
                    if i - 1 >= 0 and memory_state[i - 1].get('status', 'free') == 'free':
                        memory_state[i - 1]['size'] += block['size']
                        memory_state.pop(i)
                    break
            log.append({"step_info": f"释放进程 {req_id}", "memory_state": get_current_state(), "success": freed})

    return {"log": log}