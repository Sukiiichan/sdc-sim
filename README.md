# Hot AI in Cold Space: Thermal-Crosstalk-Aware Scheduling for Sustainable Orbital AI Clusters

This repository contains the simulation code and models for the position paper: **[Hot AI in Cold Space: Thermal-Crosstalk-Aware Scheduling for Sustainable Orbital AI Clusters](https://arxiv.org/abs/2606.26150)**.

## Overview

Terrestrial AI training faces an unsustainable energy and water crisis, positioning Orbital Data Centers (ODCs) as a "zero operational carbon" alternative. However, the sub-$10\mu\text{s}$ communication latency required for distributed Large Language Model (LLM) training forces ODCs into extreme physical density, triggering a critical **"Proximity-Thermal Paradox."** 

As high-density systems scale into Monolithic Structures (containers) or Proximity Swarms (constellations), they suffer from:
1. **Thermal-Fluid Crosstalk:** Heat traps in shared cooling loops (Container Clusters).
2. **Thermal-Radiative Crosstalk:** Mutual heating that blocks deep-space cooling radiators (Constellation Clusters).

If left unmitigated, persistent heat stagnation triggers severe thermal throttling that degrades training throughput and induces severe thermal fatigue, shortening hardware lifespans.

This repository explores the **Thermal-Aware Heterogeneity Thesis**, introducing **Thermal-Load Balancing (TLB)**. By dynamically migrating LLM workloads to the coolest available units based on instantaneous fluid temperatures or absorbed radiation, TLB resolves thermal bottlenecks to restore Model Flops Utilization (MFU) and reduces physical thermal stress.

## Codebase Structure

The simulation environment is written in Python and is divided into several modules:

- `cluster_model.py`: Defines the base classes for cluster nodes, tracking instant temperatures, processing speed (FLOPs), thermal resistance, and power thresholds.
- `container_model.py`: Implements the **Container Cluster** simulation, mimicking a monolithic structure with fluid cooling pipes and associated thermal-fluid crosstalk.
- `constellation_model.py`: Implements the **Constellation Cluster** simulation, modeling a proximity swarm of satellites using deep space radiators and modeling thermal-radiative crosstalk.
- `view_factor.py`: Calculates geometric View Factors between neighboring satellites (facing and diagonal) using PyVista and PyViewFactor for the constellation model.
- `job_model.py`: Defines the AI training workloads, modeling Data Parallelism (DP) and Pipeline Parallelism (PP) job behavior.
- `scheduler.py`: The core simulator that steps through the execution, tracks node temperatures over time, handles throttling, and measures MFU and completion time.
- `deployment.py`: Contains the algorithms for deploying jobs. Includes traditional uniform load-sharing (`even_deployment_plan`) and our proposed Thermal-Load Balancing (`greedy_deployment_plan`).
- `exp.py` / `toy_sim.py`: Entry points to run toy and full-scale experiments comparing TLB and Even deployment on different cluster architectures.
- `plot_results.py`: Scripts to generate plots from the experimental simulation logs (CSV and JSON files).
- `visualisation.html` / `visualisation.js` / `visualisation.css` & `serve_viz.py`: Frontend visualization components for interacting with and viewing the simulated heat distribution of the constellation clusters.

## Running the Experiments

To run the main simulation experiments comparing Thermal-Load Balancing (Greedy) with baseline (Even) scheduling:

```bash
python exp.py
```

This will run through the execution sequence for DP jobs in the simulated Constellation Clusters and output CSV logs tracking node temperatures, processing speeds, and step times into the `results` folder or the main directory. 

To visualize the constellation thermal output, launch the local server:
```bash
python serve_viz.py
```
Then navigate your browser to the local address to interact with the thermal view factor simulation.

## Citation

If you use this code or our paper in your research, please cite:

```bibtex
@misc{hot_ai_cold_space_2026,
      title={Hot AI in Cold Space: Thermal-Crosstalk-Aware Scheduling for Sustainable Orbital AI Clusters}, 
      author={Shuyi Chen and Zhengchang Hua and Nikos Tziritas and Georgios Theodoropoulos},
      year={2026},
      eprint={2606.26150},
      archivePrefix={arXiv},
      primaryClass={cs.DC},
      url={https://arxiv.org/abs/2606.26150}, 
}
```
