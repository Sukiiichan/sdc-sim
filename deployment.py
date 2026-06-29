def _allocate_by_scores_mono(scores, job):
    deployment_plan = {}
    total_score = sum(scores.values())
    
    if job.get_job_type() == 'DP':
        total_items = job.get_global_tokens()
    elif job.get_job_type() == 'PP':
        total_items = job.get_num_of_layers()
    else:
        raise ValueError("Invalid job type")

    num_of_nodes = len(scores)
    
    # Try to give at least 1 item to each node to avoid division by zero in progress calculation,
    # if total_items is sufficient.
    if total_items < num_of_nodes:
        # Fallback for when there are fewer items than nodes
        for node_id in scores.keys():
            deployment_plan[node_id] = 1 if total_items > 0 else 0
            total_items -= 1
        return deployment_plan

    # Give at least 1 to every node
    for node_id in scores.keys():
        deployment_plan[node_id] = 1
        
    remaining_items = total_items - num_of_nodes

    # Allocate remaining items proportionally to scores
    allocated = 0
    for node_id, score in scores.items():
        share = int(remaining_items * (score / total_score))
        deployment_plan[node_id] += share
        allocated += share
        
    # Distribute any remainder due to rounding down
    remainder = remaining_items - allocated
    # Give remainder to the nodes with the highest scores
    sorted_nodes = sorted(scores.keys(), key=lambda n: scores[n], reverse=True)
    for i in range(remainder):
        deployment_plan[sorted_nodes[i % len(sorted_nodes)]] += 1
        
    return deployment_plan

def _allocate_by_view_factors_swarm(view_factors, job):
    """
    基于深空角系数(View Factors)的严格比例启发式分配
    view_factors: 字典格式，例如 {'node_0': 0.9173, 'node_4': 0.8025, ...}
    """
    deployment_plan = {}
    total_vf = sum(view_factors.values())
    num_of_nodes = len(view_factors)
    
    # 确定总任务量
    if job.get_job_type() == 'DP':
        total_items = job.get_global_tokens()
    elif job.get_job_type() == 'PP':
        total_items = job.get_num_of_layers()
    else:
        raise ValueError("Invalid job type")

    # 兜底：任务总数少于节点数时的处理
    if total_items < num_of_nodes:
        for node_id in view_factors.keys():
            deployment_plan[node_id] = 1 if total_items > 0 else 0
            total_items -= 1
        return deployment_plan

    # 保证每个节点至少有 1 个任务兜底
    for node_id in view_factors.keys():
        deployment_plan[node_id] = 1
        
    remaining_items = total_items - num_of_nodes

    # 核心逻辑：直接按角系数的绝对物理比例切分剩余任务
    allocated = 0
    for node_id, vf in view_factors.items():
        share = int(remaining_items * (vf / total_vf))
        deployment_plan[node_id] += share
        allocated += share
        
    # 余数处理：将向下取整丢失的余数，优先补偿给角系数最大（散热最好）的节点
    remainder = remaining_items - allocated
    sorted_nodes = sorted(view_factors.keys(), key=lambda n: view_factors[n], reverse=True)
    
    for i in range(remainder):
        deployment_plan[sorted_nodes[i % len(sorted_nodes)]] += 1
        
    return deployment_plan
def container_greedy_deployment_plan(cluster, job, alpha=0.05):
    scores = {}
    for pipe in cluster.cooling_pipes:
        pipe_len = len(pipe.nodes)
        for idx, node in enumerate(pipe.nodes):
            # The closer to the front (smaller idx), the cooler the coolant.
            # Higher score for smaller idx.
            base_score = pipe_len - idx
            scores[node.node_id] = 1.0 + alpha * base_score

    return _allocate_by_scores_mono(scores, job)


def constellation_greedy_deployment_plan(cluster, job, alpha=3.0):
    
    view_factors=cluster.view_factors
    return _allocate_by_view_factors_swarm(view_factors, job)
