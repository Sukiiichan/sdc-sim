from cluster_model import BaseNode, BaseCluster
from view_factor import calculate_diag_viewfactor, calculate_facing_viewfactor

STEFAN_CONST = 5.67e-8


class ConstellationNode(BaseNode):
    def __init__(
            self,
            node_id,
            max_processing_speed,
            thermal_resistance,
            heat_capacity,
            idle_power,
            max_power,
            comm_power,
            soft_threshold_temperature=85.0 + 273.15,
            hard_threshold_temperature=100.0 + 273.15,
            chip_temperature=None,
            instant_processing_speed=0,
            **kwargs,
    ):
        super().__init__(
            node_id,
            max_processing_speed,
            thermal_resistance,
            heat_capacity,
            idle_power,
            max_power,
            comm_power,
            soft_threshold_temperature,
            hard_threshold_temperature,
            chip_temperature,
            instant_processing_speed,
        )
        self.ambience_temperature = 3.0
        if (
                "node_x" in kwargs
                and "node_y" in kwargs
                and "d" in kwargs
                and "l" in kwargs
        ):
            self.node_x = kwargs["node_x"]
            self.node_y = kwargs["node_y"]
            self.d = kwargs["d"]
            self.l = kwargs["l"]
        else:
            raise ValueError(
                "Missing required kwargs for ConstellationNode: node_x, node_y, d, l"
            )
        self.neighbor_effective_radiation_areas = {}
        self.neighbor_temperatures = {}

    def set_neighbor_effective_radiation_areas(
            self, neighbor_effective_radiation_areas
    ):
        self.neighbor_effective_radiation_areas = neighbor_effective_radiation_areas

    def update_neighbor_temperature(self, neighbor_id, neighbor_temperature):
        self.neighbor_temperatures[neighbor_id] = neighbor_temperature

    @property
    def base_space_efficiency(self):
        #this is the percentage of the node surface area that is not facing neighbors
        #not used in heat exchange calculation, just a heuristic for scheduling
        total_area = 6 * (self.l**2)
        neighbor_area_sum = sum(self.neighbor_effective_radiation_areas.values())
        factor = (total_area - neighbor_area_sum) / total_area if total_area > 0 else 1.0
        # print(
        #     f"Node {self.node_id} base space efficiency: {factor:.4f}"
        # )
        return factor
    

    def update_state(self, job, deployment_plan, time_length, cluster_time):
        if self.status == "processing" and self.progress < 100:
            if job.get_job_type() == "DP":
                allocated_batch_size = deployment_plan[self.node_id]
                processed_tokens = self.instant_processing_speed * time_length
                new_progress = (
                        self.progress
                        + processed_tokens
                        / (6 * job.get_model_parameters() * allocated_batch_size)
                        * 100
                )
            elif job.get_job_type() == "PP":
                # TODO the start times of nodes processing are different, please be ware of it
                allocated_layer_num = deployment_plan[self.node_id]
                processed_tokens = self.instant_processing_speed * time_length
                new_progress = (
                        self.progress
                        + processed_tokens
                        / (
                                job.get_k_layer()
                                * job.get_micro_batch_size()
                                * allocated_layer_num
                        )
                        * 100
                )
            else:
                raise ValueError("Invalid job type")

            if new_progress > 100:
                new_progress = 100

            self.update_temperature(time_length)
            self.update_instant_processing_speed()
            self.update_progress(
                new_progress
            )  # update progress and the node status (idle), we do it at last for accurate power calculation
        else:
            self.update_temperature(time_length)
            self.update_instant_processing_speed()

    def update_temperature(self, time_length):
        # update the node temperature after time_length of processing
        input_power = self.calculate_input_power(gamma=1)
        # if self.node_id == 1 or self.node_id == 50:
        #     print(
        #         f"Node {self.node_id} input power: {input_power:.2f} W, chip temperature: {self.chip_temperature:.2f} K"
        #     )

        # 1. 卫星作为黑体向外辐射的总热量 (Total Emission)
        # 立方体卫星5个有效散热面
        total_area = 5 * (self.l**2)
        total_emission = (
            total_area * STEFAN_CONST * (self.chip_temperature**4)  *0.5
        )  # 不是纯黑体，辐射系数0.5

        # 2. 接收来自3K太空背景的总热量 (Absorbed from Space)
        # 忽略
        # neighbor_area_sum = sum(self.neighbor_effective_radiation_areas.values())
        # space_facing_area = total_area - neighbor_area_sum
        # absorbed_from_space = (
        #     space_facing_area * STEFAN_CONST * (self.ambience_temperature**4)
        # )
        absorbed_from_space = 0.0

        # 3. 接收来自邻居的总热量 (Absorbed from Neighbors)
        absorbed_from_neighbors = 0.0
        for (
                neighbour_id,
                effective_area,
        ) in self.neighbor_effective_radiation_areas.items():
            if neighbour_id in self.neighbor_temperatures:
                neighbour_temperature = self.neighbor_temperatures[neighbour_id]
                absorbed_from_neighbors += (
                    effective_area * STEFAN_CONST * (neighbour_temperature**4) *0.5
                )

        # 4. 最终净散热 = 总发出 - 总接收 (Net Heat Removed)
        net_heat_removed = (
                total_emission - absorbed_from_space - absorbed_from_neighbors
        )
        # if self.node_id == 1 or self.node_id == 50:
        #     print(
        #         f"  -> Node {self.node_id} Total Emission: {total_emission:.4f} W, Absorbed from Space: {absorbed_from_space:.4f} W, Absorbed from Neighbors: {absorbed_from_neighbors:.4f} W, Net Heat Removed: {net_heat_removed:.4f} W"
        #     )

        self.chip_temperature += (
                time_length * (input_power - net_heat_removed) / self.heat_capacity
        )
        self.chip_temperature = max(self.chip_temperature, self.ambience_temperature)


class SquareConstellationCluster(BaseCluster):
    def __init__(self, nodes, x_cnt, y_cnt, d, l):
        super().__init__()
        self.nodes = nodes
        self.x_cnt = x_cnt
        self.y_cnt = y_cnt
        self.d = d
        self.l = l
        self.cluster_time = 0
        self._diag_view_factor = 0
        self._facing_view_factor = 0
        self.view_factors = {}
        
        self._init_view_factors()
        for node in nodes:
            self.view_factors[node.node_id] = 5.0 # initial view factor for each node (facing space)
            node.set_neighbor_effective_radiation_areas(
                self.calculate_neighbor_effective_radiation_areas(node)
            )

    def _init_view_factors(self):
        self._diag_view_factor = calculate_diag_viewfactor(self.l, self.d)
        self._facing_view_factor = calculate_facing_viewfactor(self.l, self.d)

    def calculate_neighbor_effective_radiation_areas(self, node):
        # calculate the effective radiation area of the neighbors for a node
        # only consider the 8 neighbors surrounding the node (3x3 grid)
        # calculate the effective radiation area based on the distance d and the length l of cubesat

        neighbor_effective_radiation_areas = {}
        # first find the neighbors based on the node_x and node_y
        for dr in [-1, 0, 1]:
            for dc in [-1, 0, 1]:
                if dr == 0 and dc == 0:
                    continue
                neighbor_x = node.node_x + dc
                neighbor_y = node.node_y + dr
                if (
                        neighbor_x < 0
                        or neighbor_x >= self.x_cnt
                        or neighbor_y < 0
                        or neighbor_y >= self.y_cnt
                ):
                    continue
                neighbor_id = neighbor_y * self.x_cnt + neighbor_x
                if dr == 0 or dc == 0:
                    # facing neighbor
                    neighbor_effective_radiation_areas[neighbor_id] = (
                            self._facing_view_factor * self.l ** 2
                    )
                    self.view_factors[node.node_id] -= self._facing_view_factor
                else:
                    # diagonal neighbor
                    neighbor_effective_radiation_areas[neighbor_id] = (
                            self._diag_view_factor * self.l ** 2
                    )
                    self.view_factors[node.node_id] -= self._diag_view_factor
        # print(
        #     f"Node {node.node_id} at ({node.node_x}, {node.node_y}) has neighbor effective radiation areas: {neighbor_effective_radiation_areas}"
        # )
        return neighbor_effective_radiation_areas

    def get_node_temperature_by_id(self, node_id):
        for node in self.nodes:
            if node.get_node_id() == node_id:
                return node.get_instant_temperature()
        raise ValueError(f"Node with id {node_id} not found in the cluster")

    def __repr__(self):
        return f"ConstellationCluster(nodes={len(self.nodes)})"

    def update_state(self, job, deployment_plan, time_length):
        self.cluster_time += time_length
        # update physics, status, and then update the neighbour weights and temperature value for every node
        for node in self.nodes:
            node.update_state(job, deployment_plan, time_length, self.cluster_time)

        for node in self.nodes:
            for neighbour_id in list(node.neighbor_effective_radiation_areas.keys()):
                neighbour_temperature = self.get_node_temperature_by_id(neighbour_id)
                node.update_neighbor_temperature(neighbour_id, neighbour_temperature)
