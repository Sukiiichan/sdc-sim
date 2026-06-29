from cluster_model import BaseNode, BaseCluster


class ContainerNode(BaseNode):
    def __init__(self, node_id, max_processing_speed, thermal_resistance, heat_capacity,
                 idle_power, max_power, comm_power, soft_threshold_temperature=85.0 + 273.15,
                 hard_threshold_temperature=100.0 + 273.15,
                 coolant_inlet_temperature=273.15, chip_temperature=None, instant_processing_speed=0):
        super().__init__(node_id, max_processing_speed, thermal_resistance, heat_capacity,
                         idle_power, max_power, comm_power, soft_threshold_temperature,
                         hard_threshold_temperature,
                         chip_temperature, instant_processing_speed)
        self.coolant_inlet_temperature = coolant_inlet_temperature
        self.coolant_outlet_temperature = coolant_inlet_temperature

    def get_coolant_outlet_temperature(self):
        return self.coolant_outlet_temperature

    def set_coolant_inlet_temperature(self, coolant_inlet_temperature):
        self.coolant_inlet_temperature = coolant_inlet_temperature

    def update_state(self, job, deployment_plan, coolant_k, time_length):
        if self.status == 'processing' and self.progress < 100:
            if job.get_job_type() == 'DP':
                allocated_batch_size = deployment_plan[self.node_id]
                processed_tokens = self.instant_processing_speed * time_length
                new_progress = self.progress + processed_tokens / (
                        6 * job.get_model_parameters() * allocated_batch_size) * 100
            elif job.get_job_type() == 'PP':
                # TODO the start times of nodes processing are different, please be ware of it
                allocated_layer_num = deployment_plan[self.node_id]
                processed_tokens = self.instant_processing_speed * time_length
                new_progress = self.progress + processed_tokens / (
                        job.get_k_layer() * job.get_micro_batch_size() * allocated_layer_num) * 100
            else:
                raise ValueError("Invalid job type")
            if new_progress > 100:
                new_progress = 100
            self.update_temperature(coolant_k, time_length)
            self.update_instant_processing_speed()
            self.update_progress(
                new_progress)  # update progress and the node status (idle), we do it at last for accurate power calculation
        else:
            self.update_temperature(coolant_k, time_length)
            self.update_instant_processing_speed()

    def update_temperature(self, coolant_k, time_length):
        # produce heat by processing, dissipate heat to coolant, update temperature
        input_power = self.calculate_input_power()
        dissipate_rate = (self.chip_temperature - self.coolant_inlet_temperature) / self.thermal_resistance
        new_temp = self.chip_temperature + time_length * (input_power - dissipate_rate) / self.heat_capacity
        self.chip_temperature = max(new_temp, self.coolant_inlet_temperature)
        new_coolant_temp = self.coolant_inlet_temperature + dissipate_rate * coolant_k
        # coolant = 1.0 / (mass_flow_rate * coolant_heat_capacity), set by the cluster
        self.coolant_outlet_temperature = new_coolant_temp
        # print("coolant outlet temp:", self.coolant_outlet_temperature, "dissipate rate:", dissipate_rate, "input power:", input_power)


class CoolingPipe:
    def __init__(self, pipe_id, nodes=None):
        if nodes is None:
            nodes = []
        self.pipe_id = pipe_id
        self.nodes = nodes  # each pipe is a list of nodes
        # Consider store only the node ids

    def add_node(self, node):
        self.nodes.append(node)

    def __repr__(self):
        return f"CoolingPipe(pipe_id={self.pipe_id},nodes={len(self.nodes)})"


class ContainerCluster(BaseCluster):
    def __init__(self, cooling_pipes=None, pump_initial_temperature=273.15, coolant_k=0.01):
        if cooling_pipes is None:
            cooling_pipes = []
        self.cooling_pipes = cooling_pipes  # each pipe is a list of nodes
        self.pump_initial_temperature = pump_initial_temperature
        self.coolant_k = coolant_k
        super().__init__()

    def add_cooling_pipe(self, cooling_pipe):
        # initialize the cooling pipes
        self.cooling_pipes.append(cooling_pipe)
        self.nodes.extend(cooling_pipe.nodes)

    def __repr__(self):
        return f"ContainerCluster(nodes={len(self.nodes)},cooling_pipes={len(self.cooling_pipes)})"

    def update_state(self, job, deployment_plan, time_length):
        # update the state of the cluster
        for cooling_pipe in self.cooling_pipes:
            for i in range(len(cooling_pipe.nodes)):
                node = cooling_pipe.nodes[i]
                # update the coolant inlet temperature
                if i == 0:
                    node.set_coolant_inlet_temperature(self.pump_initial_temperature)
                else:
                    node.set_coolant_inlet_temperature(cooling_pipe.nodes[i - 1].get_coolant_outlet_temperature())
        for node in self.nodes:
            node.update_state(job, deployment_plan, self.coolant_k, time_length)
