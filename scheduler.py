import json
import csv


class Scheduler:
    def __init__(self, cluster, job):
        self.cluster = cluster
        self.job = job
        self.job_type = job.get_job_type()
        self.total_iterations = job.get_num_iterations()
        self.current_iteration = 0  # indicate which iteration is being processed
        self.global_tick = 0
        self.time_length = 1
        self.deployment_plan = {}  # k: node id, v: the amount of work assigned to the node
        self.node_step_times = {}  # k: node id, v: the time to complete one step on node
        self.iteration_start_time = 0
        self.node_step_times_history = []
        self.deployment_tag = "even"

    def reset_node_step_times(self):
        cluster_type = self.cluster.__class__.__name__
        
        avg_step_time = 0
        if self.node_step_times:
            avg_step_time = sum(self.node_step_times.values()) / len(self.node_step_times)
            
        self.node_step_times_history.append({
            'iteration': self.current_iteration,
            'global_tick': self.global_tick,
            'step_times': self.node_step_times,
            'average_step_time': avg_step_time
        })

        # port the current node step time history to file
        with open(f"{cluster_type}_{self.deployment_tag}_node_step_times.json", 'w') as f:
            json.dump(self.node_step_times_history, f, indent=4)
        self.node_step_times = {}

    def run_simulation(self, deployment_plan, deployment_tag="even"):
        self.deployment_tag = deployment_tag
        cluster_type = self.cluster.__class__.__name__
        csv_filename = f"{cluster_type}_{deployment_tag}_chip_log.csv"
        
        with open(csv_filename, 'w', newline='') as csv_file:
            csv_writer = csv.writer(csv_file)
            csv_writer.writerow(['global_tick', 'node_id', 'temperature', 'processing_speed'])

            # generate deployment plan
            self.deployment_plan = deployment_plan
            for node_id in self.deployment_plan:
                self.cluster.reset_node(node_id)
            # set the selected nodes status to processing, progress = 0
            while self.current_iteration < self.total_iterations:
                self.global_tick += 1
                # cluster update all the physics
                self.cluster.update_state(self.job, self.deployment_plan, self.time_length)
                
                # log temperatures periodically (every 1000 ticks) to prevent gigantic file sizes
                if self.global_tick % 100 == 0:
                    for node in self.cluster.nodes:
                        csv_writer.writerow([self.global_tick, node.get_node_id(), node.get_instant_temperature(), node.get_instant_processing_speed()])

                # check the task completion status
                # check if all micro-batches/layers are completed
                for node_id in self.deployment_plan:
                    node_progress = self.cluster.get_node_progress(node_id)
                    if node_progress == 100:
                        if node_id not in self.node_step_times:
                            if self.job_type == 'DP':
                                t_comm = 2 * self.job.get_model_parameters() / self.cluster.get_lazer_link_bandwidth()
                                t_mem = self.job.get_c_opt()* self.job.get_model_parameters() / self.cluster.get_hbm_bandwidth()
                                extra_time = t_comm + t_mem
                            else:
                                t_bubble = 0
                                # TODO model the bubble time
                                extra_time = t_bubble

                            self.node_step_times[node_id] = self.global_tick - self.iteration_start_time + extra_time

                if len(self.node_step_times)  == len(self.deployment_plan):
                    iteration_step_time = max(self.node_step_times.values())
                    print(f"Iteration {self.current_iteration} completed in {iteration_step_time} seconds")
                    # reset for next iteration
                    self.current_iteration += 1
                    self.reset_node_step_times()
                    for node_id in self.deployment_plan:
                        self.cluster.reset_node(node_id)
                    self.iteration_start_time = self.global_tick
            print(f"Training completed in {self.global_tick} seconds")
