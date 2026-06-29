import random


class Node:
    def __init__(self, coordination, max_processing_speed, ambience_temperature, thermal_resistance, heat_capacity,
                 idle_power, soft_threshold_temperature=85.0, hard_threshold_temperature=100.0, max_power=200.0,
                 chip_instant_temperature=None, instant_processing_speed=0):
        self.coordination = coordination
        self.max_processing_speed = max_processing_speed  # in FLOPs per second
        self.ambience_temperature = ambience_temperature
        self.thermal_resistance = thermal_resistance
        self.heat_capacity = heat_capacity
        self.idle_power = idle_power
        self.soft_threshold_temperature = soft_threshold_temperature
        self.hard_threshold_temperature = hard_threshold_temperature
        self.max_power = max_power
        # If chip_instant_temperature is not provided, assume it starts at ambience temperature
        self.chip_instant_temperature = chip_instant_temperature if chip_instant_temperature is not None else ambience_temperature
        self.instant_processing_speed = instant_processing_speed  # in FLOPs per second

    def __repr__(self):
        return (
            f"Node(coord={self.coordination},max_speed={self.max_processing_speed}, ambience_temp={self.ambience_temperature}, "
            f"soft_threshold_temp={self.soft_threshold_temperature}, "
            f"hard_threshold_temp={self.hard_threshold_temperature}, "
            f"resistance={self.thermal_resistance}, capacity={self.heat_capacity}, idle_power={self.idle_power}, max_power={self.max_power}, "
            f"current_temp={self.chip_instant_temperature}, "
            f"current_speed={self.instant_processing_speed})")

    def update_state(self, active_load, time_length):
        self.update_instant_temperature(active_load, time_length)
        self.update_instant_processing_speed()

    def get_instant_temperature(self):
        return self.chip_instant_temperature

    def calculate_input_power(self, active_load, gamma=2.5):
        # calculate the input power of the node based on the processing speed
        return self.idle_power + active_load * (self.instant_processing_speed / self.max_processing_speed) * (
                self.max_power - self.idle_power) ** gamma

    def update_instant_temperature(self, active_load, time_length):
        # update the node temperature after time_length of processing
        input_power = self.calculate_input_power(active_load)
        previous_temperature = self.chip_instant_temperature
        self.chip_instant_temperature += time_length * (input_power - (
                previous_temperature - self.ambience_temperature) / self.thermal_resistance) / self.heat_capacity
        self.chip_instant_temperature = max(self.chip_instant_temperature, self.ambience_temperature)

    def update_instant_processing_speed(self, alpha=0.2):
        # throttling happens when temperature exceeds threshold
        # alpha is the minimum processing speed ratio
        if self.chip_instant_temperature < self.soft_threshold_temperature:
            self.instant_processing_speed = self.max_processing_speed
        elif self.chip_instant_temperature < self.hard_threshold_temperature:
            self.instant_processing_speed = self.max_processing_speed * (
                    1 - (self.chip_instant_temperature - self.soft_threshold_temperature) / (
                    self.hard_threshold_temperature - self.soft_threshold_temperature) * (1 - alpha))
        else:
            self.instant_processing_speed = self.max_processing_speed * alpha


class Cluster:
    def __init__(self):
        self.nodes = set()
        self.architecture_type = None
        self.topology = None  # Placeholder for future topology information (e.g., network connections, bandwidth)
        # we have two types of architecture: 1. constellation 2. large container

    def add_node(self, node: Node):
        self.nodes.add(node)

    def remove_node(self, node: Node):
        self.nodes.discard(node)

    # TODO track neighboring nodes

    def __repr__(self):
        return f"Cluster(nodes={len(self.nodes)},type={self.architecture_type},topology={self.topology})"


class Job:
    def __init__(self, overall_tokens, num_batches, model_parameters):
        self.overall_tokens = overall_tokens
        self.num_batches = num_batches
        self.model_parameters = model_parameters

    def __repr__(self):
        return (f"Job(tokens={self.overall_tokens}, batches={self.num_batches}, "
                f"params={self.model_parameters})")


def run_experiment():
    # 1. Construct a cluster of 100 nodes
    cluster = Cluster()
    num_nodes = 100

    print(f"Creating {num_nodes} nodes...")
    for i in range(num_nodes):
        # Randomize characteristics slightly for variety
        max_speed = random.uniform(80, 120)  # Tokens per second (example scale)
        amb_temp = random.uniform(-170, 120)
        r_th = random.uniform(0.03, 0.07)
        c_heat = random.uniform(8, 15)
        soft_limit = 85.0 + 273.15
        hard_limit = 100.0 + 273.15
        idle_p = random.uniform(3, 7)
        max_p = random.uniform(180, 220)

        node = Node(
            max_processing_speed=max_speed,
            ambience_temperature=amb_temp,
            soft_threshold_temperature=soft_limit,
            hard_threshold_temperature=hard_limit,
            thermal_resistance=r_th,
            heat_capacity=c_heat,
            idle_power=idle_p,
            max_power=max_p
        )
        # Initialize speed
        node.instant_processing_speed = max_speed
        cluster.add_node(node)

    # 2. Init a job with 1 million tokens
    job = Job(overall_tokens=1_000_000, num_batches=10, model_parameters=1000)
    print(f"Created Job: {job}")

    # 3. Simulation Loop
    tokens_per_batch = job.overall_tokens / job.num_batches
    tokens_per_node_per_batch = tokens_per_batch / num_nodes

    total_time = 0.0
    dt = 1.0  # Time step in seconds

    print("\nStarting Simulation (Time-Stepping dt=1.0s)...")
    print("-" * 50)

    for batch_idx in range(job.num_batches):
        print(f"Batch {batch_idx + 1}/{job.num_batches}")

        # Initialize tokens for this batch
        # Using a list to track remaining tokens for each node
        tokens_remaining = [tokens_per_node_per_batch] * num_nodes

        batch_time = 0.0

        while any(t > 0 for t in tokens_remaining):
            # One time step
            for i, node in enumerate(cluster.nodes):
                if tokens_remaining[i] > 0:
                    # Node is active
                    # Get current speed (tokens/sec)
                    current_speed = max(0.1, node.instant_processing_speed)

                    # Calculate processed amount in this step
                    processed = current_speed * dt

                    # Update tokens remaining
                    tokens_remaining[i] -= processed
                    if tokens_remaining[i] < 0:
                        tokens_remaining[i] = 0

                    # Update Physics State: Active Load = 1.0
                    node.update_state(active_load=1.0, time_length=dt)
                else:
                    # Node is idle (finished batch early)
                    # Update Physics State: Active Load = 0.0
                    node.update_state(active_load=0.0, time_length=dt)

            batch_time += dt
            total_time += dt

            # Optional: Print status every 10 seconds of batch time
            if int(batch_time) % 10 == 0:
                # Calculate average temperature for monitoring
                avg_temp = sum(n.chip_instant_temperature for n in cluster.nodes) / num_nodes
                max_temp = max(n.chip_instant_temperature for n in cluster.nodes)
                # print(f"  T={batch_time:.1f}s | Max Temp: {max_temp:.2f}C | Avg Temp: {avg_temp:.2f}C")

        # End of Batch Statistics
        avg_temp = sum(n.chip_instant_temperature for n in cluster.nodes) / num_nodes
        max_temp = max(n.chip_instant_temperature for n in cluster.nodes)
        print(f"  Batch Finished in {batch_time:.2f}s")
        print(f"  Cluster Status: Max Temp={max_temp:.2f}K, Avg Temp={avg_temp:.2f}K")

    print("-" * 50)
    print(f"Simulation Complete. Total Time: {total_time:.4f}s")


if __name__ == "__main__":
    run_experiment()
