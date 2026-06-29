document.addEventListener('DOMContentLoaded', () => {
    const state = {
        clusterMode: 'container', // 'container' | 'constellation'
        deploymentMode: 'even', // 'even' | 'greedy'
        tickIndex: 0,
        selectedIteration: 'none', // 'none' | '0' | '1' | ...
        isPlaying: false,
        data: {
            container: {
                even: { ticks: [], byTick: {}, minTemp: Infinity, maxTemp: -Infinity, iterations: [] },
                greedy: { ticks: [], byTick: {}, minTemp: Infinity, maxTemp: -Infinity, iterations: [] }
            },
            constellation: {
                even: { ticks: [], byTick: {}, minTemp: Infinity, maxTemp: -Infinity, iterations: [] },
                greedy: { ticks: [], byTick: {}, minTemp: Infinity, maxTemp: -Infinity, iterations: [] }
            }
        }
    };

    let playInterval;

    // DOM Elements
    const elements = {
        clusterRadios: document.querySelectorAll('input[name="cluster-mode"]'),
        deploymentRadios: document.querySelectorAll('input[name="deployment-mode"]'),
        iterationSelect: document.getElementById('iteration-select'),
        slider: document.getElementById('time-slider'),
        timeDisplay: document.getElementById('current-time'),
        playBtn: document.getElementById('play-pause-btn'),
        gridContainer: document.getElementById('grid-container'),
        loadingIndicator: document.getElementById('loading-indicator'),
        tooltip: document.getElementById('tooltip'),
        legendMin: document.getElementById('legend-min'),
        legendMax: document.getElementById('legend-max')
    };

    init();

    async function init() {
        try {
            await Promise.all([
                loadCSV('ContainerCluster_even_chip_log.csv', 'container', 'even'),
                loadJSON('ContainerCluster_even_node_step_times.json', 'container', 'even'),
                loadCSV('ContainerCluster_greedy_chip_log.csv', 'container', 'greedy'),
                loadJSON('ContainerCluster_greedy_node_step_times.json', 'container', 'greedy'),
                loadCSV('SquareConstellationCluster_even_chip_log.csv', 'constellation', 'even'),
                loadJSON('SquareConstellationCluster_even_node_step_times.json', 'constellation', 'even'),
                loadCSV('SquareConstellationCluster_greedy_chip_log.csv', 'constellation', 'greedy'),
                loadJSON('SquareConstellationCluster_greedy_node_step_times.json', 'constellation', 'greedy')
            ]);

            elements.loadingIndicator.classList.add('hidden');
            elements.gridContainer.classList.remove('hidden');

            setupEventListeners();
            renderLayout();
            updateSliderBounds();
            updateVisualization();
        } catch (error) {
            console.error("Failed to load data", error);
            elements.loadingIndicator.textContent = "Error loading data. Make sure the backend generated all 8 log files and the server is running.";
            elements.loadingIndicator.style.color = "#ef4444";
        }
    }

    async function loadCSV(filename, clusterMode, deploymentMode) {
        const response = await fetch(filename);
        if (!response.ok) throw new Error(`HTTP error! status: ${response.status}`);
        const text = await response.text();

        const lines = text.trim().split('\n');
        const headers = lines[0].split(',');

        const targetData = state.data[clusterMode][deploymentMode];
        let ticksSet = new Set();

        for (let i = 1; i < lines.length; i++) {
            if (!lines[i].trim()) continue;
            const values = lines[i].split(',');
            const row = {};
            headers.forEach((h, idx) => { row[h.trim()] = values[idx].trim(); });

            const tick = parseInt(row.global_tick);
            const nodeId = parseInt(row.node_id);
            const temp = parseFloat(row.temperature);
            const speed = parseFloat(row.processing_speed);

            ticksSet.add(tick);

            if (!targetData.byTick[tick]) targetData.byTick[tick] = {};
            targetData.byTick[tick][nodeId] = { temp, speed };

            if (temp < targetData.minTemp) targetData.minTemp = temp;
            if (temp > targetData.maxTemp) targetData.maxTemp = temp;
        }

        targetData.ticks = Array.from(ticksSet).sort((a, b) => a - b);
    }

    async function loadJSON(filename, clusterMode, deploymentMode) {
        const response = await fetch(filename);
        if (!response.ok) throw new Error(`HTTP error! status: ${response.status}`);
        const data = await response.json();

        const targetData = state.data[clusterMode][deploymentMode];
        targetData.iterations = data;
    }

    function setupEventListeners() {
        elements.clusterRadios.forEach(radio => {
            radio.addEventListener('change', (e) => {
                if (e.target.checked) {
                    state.clusterMode = e.target.value;
                    state.tickIndex = 0;
                    renderLayout();
                    updateSliderBounds();
                    updateVisualization();
                }
            });
        });

        elements.deploymentRadios.forEach(radio => {
            radio.addEventListener('change', (e) => {
                if (e.target.checked) {
                    state.deploymentMode = e.target.value;
                    state.tickIndex = 0;
                    updateSliderBounds();
                    updateVisualization();
                }
            });
        });

        elements.iterationSelect.addEventListener('change', (e) => {
            state.selectedIteration = e.target.value;

            if (state.selectedIteration !== 'none') {
                const targetData = state.data[state.clusterMode][state.deploymentMode];
                const iterIdx = parseInt(state.selectedIteration);
                if (targetData.iterations.length > iterIdx) {
                    const iterationStartTime = iterIdx === 0 ? 0 : targetData.iterations[iterIdx - 1].global_tick;

                    let newTickIndex = 0;
                    for (let i = 0; i < targetData.ticks.length; i++) {
                        if (targetData.ticks[i] >= iterationStartTime) {
                            newTickIndex = i;
                            break;
                        }
                    }
                    state.tickIndex = newTickIndex;
                    elements.slider.value = state.tickIndex;
                }
            }

            updateVisualization();
        });

        elements.slider.addEventListener('input', (e) => {
            state.tickIndex = parseInt(e.target.value);
            updateVisualization();
        });

        elements.playBtn.addEventListener('click', togglePlay);
    }

    function togglePlay() {
        state.isPlaying = !state.isPlaying;
        if (state.isPlaying) {
            elements.playBtn.innerHTML = '<span class="icon">⏸</span> Pause';
            playInterval = setInterval(() => {
                const targetData = state.data[state.clusterMode][state.deploymentMode];
                const maxIndex = targetData.ticks.length - 1;

                if (state.selectedIteration !== 'none') {
                    const iterIdx = parseInt(state.selectedIteration);
                    if (targetData.iterations.length > iterIdx) {
                        const iterationFinishTime = targetData.iterations[iterIdx].global_tick;
                        const currentTick = targetData.ticks[state.tickIndex];
                        if (currentTick >= iterationFinishTime) {
                            togglePlay();
                            return;
                        }
                    }
                }

                if (state.tickIndex >= maxIndex) {
                    state.tickIndex = 0; // loop back
                } else {
                    state.tickIndex++;
                }
                elements.slider.value = state.tickIndex;
                updateVisualization();
            }, 100);
        } else {
            elements.playBtn.innerHTML = '<span class="icon">▶</span> Play';
            clearInterval(playInterval);
        }
    }

    function renderLayout() {
        elements.gridContainer.innerHTML = '';

        if (state.clusterMode === 'container') {
            elements.gridContainer.className = 'grid-container container-layout';
            for (let p = 0; p < 10; p++) {
                const row = document.createElement('div');
                row.className = 'pipe-row';
                row.dataset.pipeId = `Pipe ${p}`;
                for (let i = 0; i < 10; i++) {
                    const nodeId = p + i * 10;
                    row.appendChild(createNode(nodeId));
                }
                elements.gridContainer.appendChild(row);
            }
        } else {
            elements.gridContainer.className = 'grid-container constellation-layout';
            for (let i = 0; i < 100; i++) {
                elements.gridContainer.appendChild(createNode(i));
            }
        }
    }

    function createNode(nodeId) {
        const node = document.createElement('div');
        node.className = 'node';
        node.id = `node-${nodeId}`;
        node.dataset.id = nodeId;

        node.addEventListener('mouseenter', (e) => showTooltip(e, nodeId));
        node.addEventListener('mousemove', moveTooltip);
        node.addEventListener('mouseleave', hideTooltip);

        return node;
    }

    function updateSliderBounds() {
        const targetData = state.data[state.clusterMode][state.deploymentMode];
        const ticks = targetData.ticks;
        elements.slider.max = ticks.length > 0 ? ticks.length - 1 : 0;
        elements.slider.value = state.tickIndex;

        elements.legendMin.textContent = `250.0 K`;
        elements.legendMax.textContent = `373.0 K`;
    }

    function updateVisualization() {
        const targetData = state.data[state.clusterMode][state.deploymentMode];
        const ticks = targetData.ticks;
        if (ticks.length === 0) return;

        const currentTick = ticks[state.tickIndex];
        elements.timeDisplay.textContent = `Tick: ${currentTick}`;

        const nodeData = targetData.byTick[currentTick];
        const minTemp = 250;
        const maxTemp = 373;
        const tempRange = maxTemp - minTemp;

        // Figure out finish marks for the selected iteration
        let finishedNodeIds = new Set();
        if (state.selectedIteration !== 'none' && targetData.iterations.length > parseInt(state.selectedIteration)) {
            const iterIdx = parseInt(state.selectedIteration);
            const iterData = targetData.iterations[iterIdx];

            // Calculate iteration start time:
            // It's the global_tick of the previous iteration, or 0 if it's the first iteration.
            const iterationStartTime = iterIdx === 0 ? 0 : targetData.iterations[iterIdx - 1].global_tick;

            // Step times map: { node_id: time_taken }
            const stepTimes = iterData.step_times;
            for (const [nodeIdStr, stepTime] of Object.entries(stepTimes)) {
                const finishTick = iterationStartTime + stepTime;
                if (currentTick >= finishTick) {
                    finishedNodeIds.add(parseInt(nodeIdStr));
                }
            }
        }

        const nodes = document.querySelectorAll('.node');
        nodes.forEach(node => {
            const id = parseInt(node.dataset.id);
            if (nodeData && nodeData[id]) {
                const temp = nodeData[id].temp;
                const normalized = (temp - minTemp) / tempRange;
                const hue = 120 * (1 - Math.max(0, Math.min(1, normalized)));

                node.style.backgroundColor = `hsl(${hue}, 100%, 50%)`;
                node.style.color = `hsl(${hue}, 100%, 50%)`;
            } else {
                node.style.backgroundColor = '#334155';
            }

            if (finishedNodeIds.has(id)) {
                node.classList.add('finished-mark');
            } else {
                node.classList.remove('finished-mark');
            }
        });

        if (!elements.tooltip.classList.contains('hidden')) {
            const activeNodeId = elements.tooltip.dataset.activeNodeId;
            if (activeNodeId !== undefined && nodeData && nodeData[activeNodeId]) {
                document.getElementById('tt-temp').textContent = nodeData[activeNodeId].temp.toFixed(2);
                document.getElementById('tt-speed').textContent = nodeData[activeNodeId].speed.toFixed(2);
            }
        }
    }

    function showTooltip(e, nodeId) {
        const targetData = state.data[state.clusterMode][state.deploymentMode];
        const nodeData = targetData.byTick[targetData.ticks[state.tickIndex]];
        if (!nodeData || !nodeData[nodeId]) return;

        elements.tooltip.dataset.activeNodeId = nodeId;
        document.getElementById('tt-node-id').textContent = nodeId;
        document.getElementById('tt-temp').textContent = nodeData[nodeId].temp.toFixed(2);
        document.getElementById('tt-speed').textContent = nodeData[nodeId].speed.toFixed(2);

        elements.tooltip.classList.remove('hidden');
        moveTooltip(e);
    }

    function moveTooltip(e) {
        const vizAreaRect = document.querySelector('.viz-area').getBoundingClientRect();
        elements.tooltip.style.left = `${e.clientX - vizAreaRect.left}px`;
        elements.tooltip.style.top = `${e.clientY - vizAreaRect.top - 10}px`;
    }

    function hideTooltip() {
        elements.tooltip.classList.add('hidden');
        delete elements.tooltip.dataset.activeNodeId;
    }
});
