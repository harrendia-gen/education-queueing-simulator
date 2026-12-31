# Case 4 - Education: Intelligent Digital Learning

Python simulation project for the Queueing Systems & Intelligent Networks assignment.
Designed to run in Visual Studio Code.

## 1. Included tasks
- Task 1: traffic characterization, utilization, M/M/1 queueing and system delay under traffic growth.
- Task 2: token bucket, BDP, initial TCP sending rate, fair-share congestion window, illustrative AIMD.
- Task 3: RED-A/B/C marking probability and queue-threshold delay estimates.
- Task 4: XCP aggregate feedback and RCP rate update across the five supplied network scenarios.
- Task 5: DNS cache latency and illustrative HTTP response-time comparison.
- Task 6: Edge/Cloud M/M/1 response times, request-split grid search, cache origin load.
- Task 7: Education-specific composite QoE proxy.
- Task 8: fixed bitrate, throughput-based ABR and buffer-aware ABR.
- Task 9: cross-layer comparative planning matrix across six configurations and seven network conditions.

## 2. Requirements
- Python 3.10 or newer recommended.
- Packages: numpy, pandas, matplotlib.

Install:
```bash
python -m pip install -r requirements.txt
```

Run:
```bash
python main.py
```

## 3. Open in VSCode
1. Extract `education_queueing_simulator.zip`.
2. Open VSCode.
3. Select **File > Open Folder**, then choose the extracted `education_queueing_simulator` folder.
4. Open Terminal > New Terminal.
5. (Optional) Create a virtual environment:
   - Windows: `py -m venv .venv`
   - Activate: `.venv\Scripts\Activate.ps1`
   - If PowerShell blocks activation, use Command Prompt and run `.venv\Scripts\activate.bat`.
6. Install dependencies using the command above.
7. Run `python main.py`.

## 4. Outputs
The program creates an `outputs` folder containing CSV datasets and PNG graphs for the tasks.
Use the CSV files as the numerical basis for tables in the report, and the PNG files for figures.

## 5. Important modeling notes
This is an **educational analytical/simplified simulator**, not a full packet-level simulator such as ns-3 or OMNeT++.

- Task 1 uses an M/M/1 approximation with average packet size 1,000 bytes. When utilization is >= 1, the queue is marked unstable and finite M/M/1 delay is not reported.
- Task 2 AIMD graph is illustrative: additive increase by 1 MSS per RTT and multiplicative decrease by half at selected example loss rounds.
- Task 3 uses the assignment's RED piecewise base probability. Queue-delay conversion uses packet count divided by the bottleneck packet service rate.
- Task 4 follows the supplied XCP feedback equation `phi = alpha*d*(C-y) - beta*Q` and the supplied RCP rate-update equation. Rates and queue occupancy are converted to consistent bit/second and second units.
- Task 5 uses explicit illustrative assumptions for HTTP: RTT count per connection type and effective throughput of 50 Mbps. These assumptions must be stated in the report and can be changed in `main.py`.
- Task 6 uses the assignment's M/M/1 service rates and arrival rates. The request split is selected by a grid search from 0 to 80 additional requests/s to Edge.
- Task 7's four normalized QoE indicators and their weights are **proposed assumptions**, not measured user MOS values. The assignment explicitly says this is a QoE proxy.
- Task 8 uses the supplied throughput trace, 4-second segments, bitrate ladder and 8-second initial buffer. Buffer-aware ABR is a simple heuristic designed for comparison.
- Task 9's cross-layer score is a transparent comparative planning heuristic, **not a measured protocol performance result**. A rigorous protocol-level evaluation would require implementing the protocol dynamics in ns-3/OMNeT++ or validating them with experiments.

## 6. Files you should inspect first
- `outputs/task1_congestion.csv`
- `outputs/task3_red_probability.csv`
- `outputs/task4_xcp_rcp.csv`
- `outputs/task6_server_cases.csv`
- `outputs/task7_qoe_score.csv`
- `outputs/task8_abr_summary.csv`
- `outputs/task9_configuration_summary.csv`

## 7. Reproducibility
All main sector parameters are defined at the top of `main.py`. You can change them and rerun the program.
