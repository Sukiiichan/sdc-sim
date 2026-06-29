class BaseNode:
    def __init__(self, node_id, max_processing_speed, thermal_resistance, heat_capacity, idle_power, max_power,
                 comm_power,
                 soft_threshold_temperature=85.0 + 273.15, hard_threshold_temperature=100.0 + 273.15,
                 chip_temperature=None, instant_processing_speed=0):
        self.node_id = node_id
        self.max_processing_speed = max_processing_speed  # in FLOPs per second
        self.thermal_resistance = thermal_resistance
        self.heat_capacity = heat_capacity
        self.idle_power = idle_power
        self.max_power = max_power
        self.comm_power = comm_power
        self.soft_threshold_temperature = soft_threshold_temperature
        self.hard_threshold_temperature = hard_threshold_temperature
        self.chip_temperature = chip_temperature if chip_temperature is not None else 273.15
        self.instant_processing_speed = instant_processing_speed  # in FLOPs per second
        self.progress = -1  # in terms of percentage, [0,100]
        self.status = 'idle'  # 'idle', 'processing'

    def __repr__(self):
        return (
            f"Node(node_id={self.node_id},max_speed={self.max_processing_speed}, "
            f"soft_threshold_temp={self.soft_threshold_temperature}, "
            f"hard_threshold_temp={self.hard_threshold_temperature}, "
            f"thermal_resistance={self.thermal_resistance}, "
            f"heat_capacity={self.heat_capacity}, "
            f"idle_power={self.idle_power}, max_power={self.max_power}, "
            f"comm_power={self.comm_power}, "
            f"current_temp={self.chip_temperature}, "
            f"current_speed={self.instant_processing_speed})")

    def get_instant_temperature(self):
        return self.chip_temperature

    def get_instant_processing_speed(self):
        return self.instant_processing_speed

    def get_node_id(self):
        return self.node_id

    def get_progress(self):
        return self.progress

    def get_status(self):
        return self.status

    def set_soft_threshold_temperature(self, soft_threshold_temperature):
        self.soft_threshold_temperature = soft_threshold_temperature

    def set_hard_threshold_temperature(self, hard_threshold_temperature):
        self.hard_threshold_temperature = hard_threshold_temperature

    def update_progress(self, progress):
        self.progress = progress
        if self.progress == 100 or self.progress == -1:
            self.status = 'idle'
        else:
            self.status = 'processing'

    def calculate_input_power(self, gamma=2.5):
        # calculate the input power of the node (node power consumption)
        if self.status == 'idle':
            return self.idle_power + self.comm_power
        else:
            return self.idle_power + (self.instant_processing_speed / self.max_processing_speed) ** gamma * (
                    self.max_power - self.idle_power) + self.comm_power

    def update_instant_processing_speed(self, alpha=0.1):
        # throttling happens when temperature exceeds threshold
        # alpha is the minimum processing speed ratio
        if self.chip_temperature < self.soft_threshold_temperature:
            self.instant_processing_speed = self.max_processing_speed
        elif self.chip_temperature < self.hard_threshold_temperature:
            self.instant_processing_speed = self.max_processing_speed * (
                    1 - (self.chip_temperature - self.soft_threshold_temperature) / (
                    self.hard_threshold_temperature - self.soft_threshold_temperature) * (1 - alpha))
        else:
            self.instant_processing_speed = self.max_processing_speed * alpha


class BaseCluster:
    def __init__(self):
        self.nodes = []
        self.lazer_link_bandwidth = 10 ** 5
        self.hbm_bandwidth = 1000

    def __repr__(self):
        return f"BaseCluster(nodes={len(self.nodes)})"

    def get_num_of_nodes(self):
        return len(self.nodes)

    def set_nodes(self, nodes):
        self.nodes = nodes

    def get_node_by_id(self, node_id):
        for node in self.nodes:
            if node.get_node_id() == node_id:
                return node
        raise ValueError(f"Node with id {node_id} not found in the cluster")

    def get_node_progress(self, node_id):
        node = self.get_node_by_id(node_id)
        return node.get_progress()

    def get_node_status(self, node_id):
        node = self.get_node_by_id(node_id)
        return node.get_status()

    def get_lazer_link_bandwidth(self):
        return self.lazer_link_bandwidth

    def get_hbm_bandwidth(self):
        return self.hbm_bandwidth

    def reset_node(self, node_id):
        node = self.get_node_by_id(node_id)
        node.update_progress(0)
