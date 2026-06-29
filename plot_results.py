import csv

try:
    import matplotlib.pyplot as plt
except ImportError:
    print("Error: matplotlib is required to run the plotter. Please run `pip install matplotlib` first.")
    exit(1)
import os
import numpy as np
from matplotlib.colors import TwoSlopeNorm
import json


def plot_temperature_log(csv_filename):
    if not os.path.exists(csv_filename):
        print(f"File {csv_filename} not found. Ensure you have executed experiments first!")
        return

    print(f"Plotting temperatures for {csv_filename}...")

    nodes = {}  # node_id -> list of temperatures

    with open(csv_filename, 'r') as f:
        reader = csv.DictReader(f)
        for row in reader:
            tick = int(row['global_tick'])
            node_id = row['node_id']
            temp = float(row['temperature'])

            if node_id not in nodes:
                nodes[node_id] = {'times': [], 'temps': []}

            nodes[node_id]['times'].append(tick)
            nodes[node_id]['temps'].append(temp)

    plt.figure(figsize=(12, 7))

    # plot line
    for node_id, data in nodes.items():
        plt.plot(data['times'], data['temps'], label=f"Node {node_id}")

    cluster_name = csv_filename.split('_')[0]
    plt.title(f"Node Temperatures over Time - {cluster_name}")
    plt.xlabel('Time (global_tick)')
    plt.ylabel('Temperature (K)')
    plt.legend(bbox_to_anchor=(1.01, 1), loc='upper left', prop={'size': 8})
    plt.grid(True, linestyle="--", alpha=0.6)
    plt.tight_layout()

    output_filename = csv_filename.replace('.csv', '_temperatures.png')
    plt.savefig(output_filename, dpi=150)
    print(f"Successfully visually plotted temperatures to {output_filename}")
    plt.close()


def plot_processing_speed_log(csv_filename):
    if not os.path.exists(csv_filename):
        print(f"File {csv_filename} not found. Ensure you have executed experiments first!")
        return

    print(f"Plotting processing speeds for {csv_filename}...")

    nodes = {}  # node_id -> list of processing speeds

    with open(csv_filename, 'r') as f:
        reader = csv.DictReader(f)
        for row in reader:
            tick = int(row['global_tick'])
            node_id = row['node_id']
            if 'processing_speed' in row:
                speed = float(row['processing_speed'])
            else:
                speed = 100.0  # Default if not present

            if node_id not in nodes:
                nodes[node_id] = {'times': [], 'speeds': []}

            nodes[node_id]['times'].append(tick)
            nodes[node_id]['speeds'].append(speed)

    plt.figure(figsize=(12, 7))

    # plot line
    for node_id, data in nodes.items():
        plt.plot(data['times'], data['speeds'], label=f"Node {node_id}")

    cluster_name = csv_filename.split('_')[0]
    plt.title(f"Node Processing Speeds over Time - {cluster_name}")
    plt.xlabel('Time (global_tick)')
    plt.ylabel('Processing Speed (%)')
    plt.legend(bbox_to_anchor=(1.01, 1), loc='upper left', prop={'size': 8})
    plt.grid(True, linestyle="--", alpha=0.6)
    plt.tight_layout()

    output_filename = csv_filename.replace('.csv', '_speeds.png')
    plt.savefig(output_filename, dpi=150)
    print(f"Successfully visually plotted processing speeds to {output_filename}")
    plt.close()


def plot_node_stats(csv_filename, target_node_id):
    if not os.path.exists(csv_filename):
        print(f"File {csv_filename} not found. Ensure you have executed experiments first!")
        return

    print(f"Plotting stats for Node {target_node_id} in {csv_filename}...")

    times = []
    temps = []
    speeds = []

    with open(csv_filename, 'r') as f:
        reader = csv.DictReader(f)
        for row in reader:
            if str(row['node_id']) == str(target_node_id):
                tick = int(row['global_tick'])
                temp = float(row['temperature'])
                if 'processing_speed' in row:
                    speed = float(row['processing_speed'])
                else:
                    speed = 100.0

                times.append(tick)
                temps.append(temp)
                speeds.append(speed)

    if not times:
        print(f"No data found for node {target_node_id} in {csv_filename}")
        return

    fig, ax1 = plt.subplots(figsize=(12, 7))

    cluster_name = csv_filename.split('_')[0]
    plt.title(f"Node {target_node_id} Stats over Time - {cluster_name}")

    color = 'tab:red'
    ax1.set_xlabel('Time (global_tick)')
    ax1.set_ylabel('Temperature (K)', color=color)
    line1 = ax1.plot(times, temps, color=color, label='Temperature')
    ax1.tick_params(axis='y', labelcolor=color)
    ax1.grid(True, linestyle="--", alpha=0.6)

    ax2 = ax1.twinx()
    color = 'tab:blue'
    ax2.set_ylabel('Processing Speed (%)', color=color)
    line2 = ax2.plot(times, speeds, color=color, label='Processing Speed')
    ax2.tick_params(axis='y', labelcolor=color)

    lines = line1 + line2
    labels = [l.get_label() for l in lines]
    ax1.legend(lines, labels, loc='upper left')

    fig.tight_layout()

    output_filename = csv_filename.replace('.csv', f'_node_{target_node_id}_stats.png')
    plt.savefig(output_filename, dpi=150)
    print(f"Successfully visually plotted node {target_node_id} stats to {output_filename}")
    plt.close()


def plot_heatmap(container_size=(8, 8), constellation_size=(6, 6)):
    clusters = {
        "Container_Even": "ContainerCluster_even_chip_log.csv",
        "Container_Greedy": "ContainerCluster_greedy_chip_log.csv",
        "Constellation_Even": "SquareConstellationCluster_even_chip_log.csv",
        "Constellation_Greedy": "SquareConstellationCluster_greedy_chip_log.csv"
    }

    # 2x2 grid
    fig, axes = plt.subplots(2, 2, figsize=(14, 12))

    layout = [
        ("Container_Even", axes[0, 0], "Monolithic (Baseline)"),
        ("Container_Greedy", axes[0, 1], "Monolithic (TLB)"),
        ("Constellation_Even", axes[1, 0], "Proximity Swarm (Baseline)"),
        ("Constellation_Greedy", axes[1, 1], "Proximity Swarm (TLB)")
    ]

    soft_threshold = 85.0 + 273.15

    cluster_dims = {
        "Container_Even": container_size,
        "Container_Greedy": container_size,
        "Constellation_Even": constellation_size,
        "Constellation_Greedy": constellation_size
    }

    avg_temps = {}
    for key, filename in clusters.items():
        if not os.path.exists(filename):
            print(f"File {filename} not found!")
            continue

        json_filename = filename.replace('_chip_log.csv', '_node_step_times.json')
        step_times = {}
        iteration_end_time = float('inf')
        if os.path.exists(json_filename):
            with open(json_filename, 'r') as f:
                data = json.load(f)
                if len(data) > 0 and 'step_times' in data[0]:
                    step_times = {int(k): float(v) for k, v in data[0]['step_times'].items()}
                    if step_times:
                        iteration_end_time = max(step_times.values())

        node_temp_sum = {}
        node_temp_count = {}
        with open(filename, 'r') as f:
            reader = csv.DictReader(f)
            for row in reader:
                node_id = int(row['node_id'])
                tick = float(row['global_tick'])
                temp = float(row['temperature'])

                if tick <= iteration_end_time:
                    if node_id not in node_temp_sum:
                        node_temp_sum[node_id] = 0.0
                        node_temp_count[node_id] = 0
                    node_temp_sum[node_id] += temp
                    node_temp_count[node_id] += 1

        node_avg_temp = {n: node_temp_sum[n] / node_temp_count[n] for n in node_temp_sum}

        rows, cols = cluster_dims[key]
        matrix = np.zeros((rows, cols))
        for i in range(rows):
            for j in range(cols):
                node_id = i * cols + j
                if node_id in node_avg_temp:
                    matrix[i, j] = node_avg_temp[node_id]
                else:
                    matrix[i, j] = np.nan  # If missing data
        avg_temps[key] = matrix

    all_vals = [val for matrix in avg_temps.values() for val in matrix.flatten() if not np.isnan(val)]
    if not all_vals:
        print("No valid temperature data found.")
        return

    global_min = min(all_vals)
    global_max = max(all_vals)

    hard_threshold = 100.0 + 273.15

    # Ensure 373.15 is at the top (red) and soft_threshold is in the center (orange),
    # while maintaining equal distance between ticks.
    vmax = max(global_max, hard_threshold)
    max_dist = vmax - soft_threshold
    vmin = soft_threshold - max_dist

    norm = TwoSlopeNorm(vmin=vmin, vcenter=soft_threshold, vmax=vmax)

    for key, ax, title in layout:
        data = avg_temps[key]
        rows, cols = cluster_dims[key]
        im = ax.imshow(data, cmap='YlOrRd', norm=norm, aspect='auto')
        ax.set_title(title)
        ax.set_xticks(range(cols))
        ax.set_yticks(range(rows))
        ax.set_xlabel("Node X")
        if "Container" in title:
            ax.set_ylabel("Node Y (Pipe)")
        else:
            ax.set_ylabel("Node Y")

        for i in range(rows):
            for j in range(cols):
                if not np.isnan(data[i, j]):
                    # Annotate temp
                    color = "white" if data[i, j] > soft_threshold + (vmax - vmin) * 0.1 else "black"
                    ax.text(j, i, f"{data[i, j]:.1f}", ha="center", va="center", color=color, fontsize=8)

    cbar = fig.colorbar(im, ax=axes.ravel().tolist(), orientation='vertical', fraction=0.02, pad=0.04, extend='both')
    cbar.set_label('Average Temperature (K)', rotation=270, labelpad=15)

    # Mark soft threshold
    cbar.ax.axhline(soft_threshold, color='black', linewidth=2, linestyle='--')

    plt.suptitle("Average Node Temperatures Over the Iteration", fontsize=16)
    fig.text(0.5, 0.02, '-- Soft threshold', ha='center', va='center', fontsize=12)

    output_filename = "heatmap_results.png"
    plt.savefig(output_filename, dpi=150, bbox_inches='tight')
    print(f"Successfully visually plotted heatmaps to {output_filename}")
    plt.close()


def calculate_mfu(step_time, node_num):
    result = 6 * 1000 * 20000 / (step_time * node_num * 100)
    return result


def plot_tail_latency_mfu(container_size=(8, 8), constellation_size=(6, 6)):
    cases = [
        {
            "name": "Monolithic",
            "baseline": "ContainerCluster_even_node_step_times.json",
            "tlb": "ContainerCluster_greedy_node_step_times.json",
            "size": container_size
        },
        {
            "name": "Proximity Swarm",
            "baseline": "SquareConstellationCluster_even_node_step_times.json",
            "tlb": "SquareConstellationCluster_greedy_node_step_times.json",
            "size": constellation_size
        }
    ]

    import json
    import os

    fig, axes = plt.subplots(1, 2, figsize=(14, 6))

    for idx, case in enumerate(cases):
        ax = axes[idx]
        title = case["name"]
        num_nodes = case["size"][0] * case["size"][1]
        
        mfu_texts = []
        all_times = []
        import numpy as np
        
        plot_data = {}
        for policy, file_key, color in [("Baseline", "baseline", "tab:blue"), ("TLB", "tlb", "tab:orange")]:
            filename = case[file_key]
            if os.path.exists(filename):
                with open(filename, 'r') as f:
                    data = json.load(f)
                    if len(data) > 0 and 'step_times' in data[0]:
                        step_times = data[0]['step_times'].values()
                        raw_sorted_times = sorted([float(v) for v in step_times])
                        
                        plot_times = [(v * 2) / 10000 for v in raw_sorted_times]
                        plot_data[policy] = (plot_times, color)
                        all_times.extend(plot_times)
                        
                        max_time = raw_sorted_times[-1] if raw_sorted_times else 1.0
                        mfu = calculate_mfu(max_time, num_nodes)
                        mfu_texts.append(f"{policy} MFU: {mfu * 100:.1f}%")

        width = 0.4
        if "Baseline" in plot_data and "TLB" in plot_data:
            b_times, b_color = plot_data["Baseline"]
            t_times, t_color = plot_data["TLB"]
            x = np.arange(len(b_times))
            ax.bar(x - width/2, b_times, width, label="Baseline", color=b_color)
            ax.bar(x + width/2, t_times, width, label="TLB", color=t_color)
        else:
            for policy, (times, color) in plot_data.items():
                x = np.arange(len(times))
                ax.bar(x, times, label=policy, color=color)

        if all_times:
            min_y = min(all_times)
            max_y = max(all_times)
            margin = (max_y - min_y) * 0.05 if max_y > min_y else max_y * 0.05
            ax.set_ylim(min_y - margin, max_y + margin)

        ax.set_title(f"{title}")
        ax.set_xlabel("Node Rank (Fastest to Slowest)")
        ax.set_ylabel("Node Computation Time (ticks)")
        ax.legend()
        ax.grid(True, linestyle="--", alpha=0.6, axis='y')
        
        if mfu_texts:
            text_str = " | ".join(mfu_texts)
            ax.text(0.5, 0.05, text_str, transform=ax.transAxes, ha='center', va='bottom', 
                    bbox=dict(facecolor='white', alpha=0.8, edgecolor='gray'))

    plt.suptitle("Tail Latency & MFU", fontsize=16)
    plt.tight_layout()
    output_filename = "tail_latency_mfu.png"
    plt.savefig(output_filename, dpi=150, bbox_inches='tight')
    print(f"Successfully visually plotted tail latency to {output_filename}")
    plt.close()


def plot_node_tracks(target_node_id=21, time_length=None):
    import csv
    import os
    import matplotlib.pyplot as plt

    files = {
        "Baseline": "SquareConstellationCluster_even_chip_log.csv",
        "TLB": "SquareConstellationCluster_greedy_chip_log.csv"
    }

    plt.figure(figsize=(10, 6))

    for policy, filename in files.items():
        if not os.path.exists(filename):
            print(f"File {filename} not found!")
            continue

        times = []
        temps = []
        with open(filename, 'r') as f:
            reader = csv.DictReader(f)
            for row in reader:
                node_id = int(row['node_id'])
                if node_id == target_node_id:
                    tick = float(row['global_tick'])
                    if time_length is None or tick <= time_length:
                        times.append(tick)
                        temps.append(float(row['temperature']))
        
        if times:
            plt.plot(times, temps, label=policy, linewidth=2)

    plt.title(f"Constellation Central Node (ID: {target_node_id}) Temperature Tracks")
    plt.xlabel("Time (global_tick)")
    plt.ylabel("Temperature (K)")
    plt.legend()
    plt.grid(True, linestyle="--", alpha=0.6)
    
    output_filename = "node_tracks.png"
    plt.tight_layout()
    plt.savefig(output_filename, dpi=150, bbox_inches='tight')
    print(f"Successfully visually plotted node tracks to {output_filename}")
    plt.close()


def calculate_mttf_ratio():
    import math
    import os
    import csv

    ea = 0.685
    kb = 8.617 * 10**(-5)

    cases = [
        {
            "name": "Constellation (Center Node 21)",
            "node_id": 21,
            "greedy": "SquareConstellationCluster_greedy_chip_log.csv",
            "even": "SquareConstellationCluster_even_chip_log.csv"
        },
        {
            "name": "Container (Outlet Node 63)",
            "node_id": 63,
            "greedy": "ContainerCluster_greedy_chip_log.csv",
            "even": "ContainerCluster_even_chip_log.csv"
        }
    ]

    for case in cases:
        greedy_temps = {}
        if os.path.exists(case["greedy"]):
            with open(case["greedy"], 'r') as f:
                reader = csv.DictReader(f)
                for row in reader:
                    if int(row['node_id']) == case["node_id"]:
                        greedy_temps[float(row['global_tick'])] = float(row['temperature'])

        even_temps = {}
        if os.path.exists(case["even"]):
            with open(case["even"], 'r') as f:
                reader = csv.DictReader(f)
                for row in reader:
                    if int(row['node_id']) == case["node_id"]:
                        even_temps[float(row['global_tick'])] = float(row['temperature'])

        list_A = []
        list_B = []
        for tick in greedy_temps:
            if tick in even_temps:
                t1 = greedy_temps[tick]
                t2 = even_temps[tick]
                list_A.append(math.exp(-ea / (kb * t2)))
                list_B.append(math.exp(-ea / (kb * t1)))

        if list_A and list_B:
            ratio = sum(list_A) / sum(list_B)
            print(f"MTTF Ratio for {case['name']}: {ratio:.4f}")
        else:
            print(f"No matching time steps found for {case['name']}.")

if __name__ == "__main__":
    # clusters = ["ContainerCluster_even_chip_log.csv", "SquareConstellationCluster_even_chip_log.csv",
    #             "ContainerCluster_greedy_chip_log.csv", "SquareConstellationCluster_greedy_chip_log.csv"]
    # for cluster_log in clusters:
    #     plot_temperature_log(cluster_log)
    #     plot_processing_speed_log(cluster_log)
    #
    #     # Plot stats for node 0 as an example.
    #     plot_node_stats(cluster_log, 0)

    plot_heatmap(container_size=(8, 8), constellation_size=(6, 6))
    plot_tail_latency_mfu(container_size=(8, 8), constellation_size=(6, 6))
    plot_node_tracks(target_node_id=21, time_length=5000)
    calculate_mttf_ratio()
