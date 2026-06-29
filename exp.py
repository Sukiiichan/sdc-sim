from container_model import ContainerNode, ContainerCluster, CoolingPipe
from constellation_model import (
    ConstellationNode,
    SquareConstellationCluster,
)
from job_model import JobWithAsymmetricDataParallelism
from scheduler import Scheduler

from deployment import (
    container_greedy_deployment_plan,
    constellation_greedy_deployment_plan,
)


def even_deployment_plan(cluster, job):
    # create simple deployment plan
    num_of_nodes = cluster.get_num_of_nodes()
    deployment_plan = {}
    if job.get_job_type() == "DP":
        # divide the job into num_of_nodes micro-batches
        total_tokens = job.get_global_tokens()
        tokens_per_node = total_tokens // num_of_nodes
        remaining_tokens = total_tokens % num_of_nodes
        for i in range(num_of_nodes):
            if i < remaining_tokens:
                deployment_plan[i] = tokens_per_node + 1
            else:
                deployment_plan[i] = tokens_per_node
        return deployment_plan
    elif job.get_job_type() == "PP":
        # allocate the job layers to nodes
        total_layers = job.get_num_of_layers()
        if total_layers < num_of_nodes:
            # only allocate one layer to each node until layers run out
            for i in range(num_of_nodes):
                if i < total_layers:
                    deployment_plan[i] = 1
                else:
                    deployment_plan[i] = 0
        else:
            # randomly allocate layers to nodes, each node gets at least one layer
            layers_per_node = total_layers // num_of_nodes
            remaining_layers = total_layers % num_of_nodes
            for i in range(num_of_nodes):
                if i < remaining_layers:
                    deployment_plan[i] = layers_per_node + 1
                else:
                    deployment_plan[i] = layers_per_node
        return deployment_plan
    else:
        raise ValueError("Invalid job type")


def create_toy_container_cluster(node_num, pipe_num):
    # create a toy cluster with 10 nodes
    nodes = []
    for i in range(node_num):
        # Using realistic heavy AI workload constants: max power 1000W, specific heat mass 50000 J/K
        node = ContainerNode(
            node_id=i,
            max_processing_speed=100,
            thermal_resistance=0.1,
            heat_capacity=50000,
            idle_power=50,
            max_power=1000,
            comm_power=50,
        )
        node.set_soft_threshold_temperature(85.0 + 273.15)
        node.set_hard_threshold_temperature(100.0 + 273.15)
        nodes.append(node)

    cooling_pipes = [CoolingPipe(f"pipe_{p}", []) for p in range(pipe_num)]
    for i, node in enumerate(nodes):
        cooling_pipes[i % pipe_num].add_node(node)

    container = ContainerCluster(cooling_pipes=cooling_pipes)
    container.set_nodes(nodes)

    return container


def create_toy_constellation_cluster(x_cnt, y_cnt, d, l):
    cols = x_cnt
    rows = y_cnt

    nodes = []
    for i in range(rows):
        for j in range(cols):
            node_id = i * cols + j
            node = ConstellationNode(
                node_id=node_id,
                max_processing_speed=100,
                thermal_resistance=0.1,
                heat_capacity=200000,
                idle_power=1000,
                max_power=18000,
                comm_power=50,
                soft_threshold_temperature=85.0 + 273.15,
                hard_threshold_temperature=95.0 + 273.15,
                node_x=j,
                node_y=i,
                d=d,
                l=l,
            )
            nodes.append(node)

    cluster = SquareConstellationCluster(
        nodes=nodes, x_cnt=x_cnt, y_cnt=y_cnt, d=d, l=l
    )
    return cluster


def run_toy_experiment():
    print("Running Container Cluster DP Experiment (Even):")
    cluster_even = create_toy_container_cluster(64, 8)
    dp_job_even = JobWithAsymmetricDataParallelism(
        global_tokens=20000, num_iterations=1, model_parameters=1000
    )
    toy_scheduler_even = Scheduler(cluster_even, dp_job_even)
    deployment_plan_even = even_deployment_plan(cluster_even, dp_job_even)
    toy_scheduler_even.run_simulation(deployment_plan_even, deployment_tag="even")

    print("\nRunning Container Cluster DP Experiment (Greedy):")
    cluster_greedy = create_toy_container_cluster(64, 8)
    dp_job_greedy = JobWithAsymmetricDataParallelism(
        global_tokens=20000, num_iterations=1, model_parameters=1000
    )
    toy_scheduler_greedy = Scheduler(cluster_greedy, dp_job_greedy)
    deployment_plan_greedy = container_greedy_deployment_plan(
        cluster_greedy, dp_job_greedy
    )
    toy_scheduler_greedy.run_simulation(deployment_plan_greedy, deployment_tag="greedy")

    print("\nRunning Constellation Cluster DP Experiment (Even):")
    constellation_even = create_toy_constellation_cluster(6, 6, 3, 3)
    dp_job2_even = JobWithAsymmetricDataParallelism(
        global_tokens=20000, num_iterations=1, model_parameters=1000
    )
    toy_scheduler2_even = Scheduler(constellation_even, dp_job2_even)
    deployment_plan2_even = even_deployment_plan(constellation_even, dp_job2_even)
    toy_scheduler2_even.run_simulation(deployment_plan2_even, deployment_tag="even")

    print("\nRunning Constellation Cluster DP Experiment (Greedy):")
    constellation_greedy = create_toy_constellation_cluster(6, 6, 3, 3)
    dp_job2_greedy = JobWithAsymmetricDataParallelism(
        global_tokens=20000, num_iterations=1, model_parameters=1000
    )
    toy_scheduler2_greedy = Scheduler(constellation_greedy, dp_job2_greedy)
    deployment_plan2_greedy = constellation_greedy_deployment_plan(
        constellation_greedy, dp_job2_greedy
    )
    toy_scheduler2_greedy.run_simulation(
        deployment_plan2_greedy, deployment_tag="greedy"
    )


if __name__ == "__main__":
    run_toy_experiment()
