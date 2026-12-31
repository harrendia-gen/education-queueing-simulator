
"""
Case 4 - Education: Intelligent Digital Learning
Analytical + simplified discrete-time simulation for Queueing Systems assignment.
Outputs: outputs/*.csv and outputs/*.png
"""
from pathlib import Path
import math
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

OUT = Path("outputs")
OUT.mkdir(exist_ok=True)

# =========================
# PARAMETERS FROM ASSIGNMENT
# =========================
C_MBPS = 150.0
RTT_MS = 40.0
N_FLOWS = 100
TRAFFIC = {"Interactive": 20.0, "Video": 80.0, "Bulk/Data": 30.0}
TOTAL_MBPS = sum(TRAFFIC.values())
CACHE_HIT_INITIAL = 0.75
TARGET_DELAY_MS = 150.0
TARGET_LOSS = 0.01
PACKET_BYTES = 1000
MSS_BYTES = 1460
ROUTER_BUFFER_PACKETS = 500

# Common transport/application parameters in the assignment
TOKEN_RATE_MBPS = 0.80 * C_MBPS
TOKEN_BUCKET_MB = 2.0
PEAK_RATE_MBPS = 1.20 * C_MBPS
RED_CONFIGS = {
    "RED-A": (30, 100, 0.05),
    "RED-B": (50, 150, 0.10),
    "RED-C": (80, 250, 0.20),
}
XCP_ALPHA, XCP_BETA = 0.4, 0.226
RCP_ALPHA, RCP_BETA, RCP_INTERVAL_MS = 0.4, 0.2, 10.0
VIDEO_SEGMENT_S = 4.0
VIDEO_BITRATES = [0.5, 1, 2, 4, 8]
INITIAL_BUFFER_S = 8.0
THROUGHPUT_TRACE = [6, 8, 4, 2, 1, 3, 5, 8, 4, 6]

def save_csv(name, rows):
    pd.DataFrame(rows).to_csv(OUT / name, index=False)

def plot_line(x, series, title, xlabel, ylabel, filename):
    plt.figure(figsize=(8, 4.8))
    for label, y in series.items():
        plt.plot(x, y, marker="o", label=label)
    plt.title(title)
    plt.xlabel(xlabel); plt.ylabel(ylabel)
    plt.grid(True, alpha=.3); plt.legend()
    plt.tight_layout(); plt.savefig(OUT / filename, dpi=160); plt.close()

def plot_bar(labels, values, title, ylabel, filename):
    plt.figure(figsize=(8, 4.8))
    plt.bar(labels, values)
    plt.title(title); plt.ylabel(ylabel); plt.grid(axis="y", alpha=.3)
    plt.tight_layout(); plt.savefig(OUT / filename, dpi=160); plt.close()

# =========================
# TASK 1: TRAFFIC + M/M/1
# =========================
def task1():
    # Packet service rate: bottleneck bits/s divided by average packet bits.
    mu_pps = C_MBPS * 1e6 / (PACKET_BYTES * 8)
    rows = []
    factors = [1.0, 1.2, 1.5, 2.0]
    util, delays = [], []
    for f in factors:
        offered = TOTAL_MBPS * f
        lam_pps = offered * 1e6 / (PACKET_BYTES * 8)
        rho = lam_pps / mu_pps
        stable = rho < 1
        if stable:
            # M/M/1: mean time in system W=1/(mu-lambda), queue wait Wq=rho/(mu-lambda)
            w_ms = 1000 / (mu_pps - lam_pps)
            wq_ms = 1000 * rho / (mu_pps - lam_pps)
        else:
            w_ms = float("inf")
            wq_ms = float("inf")
        rows.append({
            "traffic_increase": f"{int((f-1)*100)}%",
            "offered_load_Mbps": offered,
            "utilization": rho,
            "queueing_delay_ms_M_M_1": wq_ms,
            "system_delay_ms_M_M_1": w_ms,
            "stable": stable
        })
        util.append(rho); delays.append(w_ms if stable else np.nan)
    save_csv("task1_congestion.csv", rows)
    plot_line([0,20,50,100], {"Utilization": util},
              "Task 1 - Utilization vs Traffic Increase", "Traffic increase (%)",
              "Utilization (rho)", "task1_utilization.png")
    plot_line([0,20,50,100], {"M/M/1 system delay (stable only)": delays},
              "Task 1 - System Delay vs Traffic Increase", "Traffic increase (%)",
              "System delay (ms)", "task1_delay.png")
    # Traffic profile characterization
    characteristics = [
        {"traffic":"Interactive","rate_Mbps":20,"arrival_pattern":"Request-response; short flows",
         "burstiness":"Bursty around login, quiz and class interaction","delay_sensitivity":"High",
         "reliability":"High; requests and submissions should complete"},
        {"traffic":"Video","rate_Mbps":80,"arrival_pattern":"Sustained streaming plus segment bursts",
         "burstiness":"Moderate to high","delay_sensitivity":"High for live class; moderate for VOD",
         "reliability":"Continuity important; limited loss tolerated"},
        {"traffic":"Bulk/Data","rate_Mbps":30,"arrival_pattern":"File transfers and background uploads",
         "burstiness":"Bursty, often long-lived","delay_sensitivity":"Low to moderate",
         "reliability":"High completeness; delay tolerant"},
    ]
    save_csv("task1_traffic_characterization.csv", characteristics)
    return rows

# =========================
# TASK 2: TOKEN BUCKET + TCP
# =========================
def task2():
    excess_rate = PEAK_RATE_MBPS - TOKEN_RATE_MBPS
    max_burst_s = TOKEN_BUCKET_MB * 8 / excess_rate
    bdp_mbit = C_MBPS * (RTT_MS / 1000)
    bdp_mbyte = bdp_mbit / 8
    initial_cwnd_bytes = 10 * MSS_BYTES
    initial_rate_mbps = initial_cwnd_bytes * 8 / (RTT_MS / 1000) / 1e6
    fair_share_mbps = C_MBPS / N_FLOWS
    fair_cwnd_bytes = fair_share_mbps * 1e6 * (RTT_MS/1000) / 8
    rows = [
        {"metric":"Token generation rate","value":TOKEN_RATE_MBPS,"unit":"Mbps"},
        {"metric":"Peak sending rate","value":PEAK_RATE_MBPS,"unit":"Mbps"},
        {"metric":"Maximum burst duration at peak rate","value":max_burst_s,"unit":"seconds"},
        {"metric":"Bucket burst capacity","value":TOKEN_BUCKET_MB,"unit":"MB"},
        {"metric":"Bandwidth-delay product","value":bdp_mbit,"unit":"Mbit"},
        {"metric":"Bandwidth-delay product","value":bdp_mbyte,"unit":"MB"},
        {"metric":"Initial congestion window","value":initial_cwnd_bytes,"unit":"bytes"},
        {"metric":"Initial TCP sending rate (10 MSS / RTT)","value":initial_rate_mbps,"unit":"Mbps"},
        {"metric":"Fair-share throughput per flow","value":fair_share_mbps,"unit":"Mbps"},
        {"metric":"CWND for fair-share throughput","value":fair_cwnd_bytes,"unit":"bytes"},
    ]
    save_csv("task2_token_tcp.csv", rows)
    # Illustrative AIMD cwnd evolution: additive increase, multiplicative decrease at selected loss events.
    cwnd = 10.0
    evolution = []
    for rtt in range(1, 41):
        if rtt in (12, 25, 34):
            cwnd *= 0.5
            event = "packet loss: halve cwnd"
        else:
            cwnd += 1.0
            event = "additive increase"
        evolution.append({"RTT_round":rtt,"cwnd_MSS":cwnd,"event":event})
    save_csv("task2_aimd_evolution.csv", evolution)
    plot_line([r["RTT_round"] for r in evolution],
              {"TCP AIMD cwnd (MSS)": [r["cwnd_MSS"] for r in evolution]},
              "Task 2 - Illustrative TCP AIMD Congestion Window",
              "RTT round", "Congestion window (MSS)", "task2_aimd.png")
    return rows

# =========================
# TASK 3: RED / DROPTAIL
# =========================
def task3():
    q_values = list(range(0, 301, 5))
    all_rows = []
    for name, (qmin, qmax, pmax) in RED_CONFIGS.items():
        for q in q_values:
            if q < qmin: p = 0.0
            elif q >= qmax: p = 1.0
            else: p = pmax * (q-qmin)/(qmax-qmin)
            # Queueing delay from packet count / packet service rate.
            service_pps = C_MBPS*1e6/(PACKET_BYTES*8)
            qdelay_ms = q/service_pps*1000
            all_rows.append({"configuration":name,"average_queue_packets":q,
                             "base_marking_probability":p,"estimated_queue_delay_ms":qdelay_ms})
    save_csv("task3_red_probability.csv", all_rows)
    plt.figure(figsize=(8,4.8))
    for name in RED_CONFIGS:
        sub = [r for r in all_rows if r["configuration"]==name]
        plt.plot([r["average_queue_packets"] for r in sub],
                 [r["base_marking_probability"] for r in sub], label=name)
    plt.title("Task 3 - RED Base Marking Probability")
    plt.xlabel("Average queue length (packets)"); plt.ylabel("Base marking probability")
    plt.grid(True, alpha=.3); plt.legend(); plt.tight_layout()
    plt.savefig(OUT/"task3_red_probability.png", dpi=160); plt.close()
    # Queue threshold delay comparison
    threshold_rows=[]
    for name,(qmin,qmax,pmax) in RED_CONFIGS.items():
        for label,q in [("min",qmin),("max",qmax)]:
            threshold_rows.append({"configuration":name,"threshold":label,
                                   "queue_packets":q,
                                   "estimated_delay_ms":q/(C_MBPS*1e6/(PACKET_BYTES*8))*1000})
    save_csv("task3_red_threshold_delay.csv", threshold_rows)
    return all_rows

# =========================
# TASK 4: XCP + RCP
# =========================
def task4():
    scenarios = [
        ("Underload",0.60,20),("Normal",0.80,50),("Near saturation",0.95,100),
        ("Congestion",1.20,200),("Severe congestion",1.50,400)
    ]
    rows=[]
    d=RTT_MS/1000
    for name,load_factor,q_packets in scenarios:
        y=load_factor*C_MBPS*1e6
        q_bits=q_packets*PACKET_BYTES*8
        # XCP aggregate feedback phi = alpha*d*(C-y)-beta*Q
        phi=XCP_ALPHA*d*(C_MBPS*1e6-y)-XCP_BETA*q_bits
        # RCP update; initial rate is y/N, Q is converted to bits as specified.
        R0=y/N_FLOWS
        T=RCP_INTERVAL_MS/1000
        multiplier=1+(T/d)*((RCP_ALPHA*(C_MBPS*1e6-y)-RCP_BETA*q_bits/d)/(C_MBPS*1e6))
        R1=max(0.0,R0*multiplier)
        rows.append({"scenario":name,"aggregate_input_Mbps":load_factor*C_MBPS,
                     "queue_packets":q_packets,"queue_bits":q_bits,
                     "XCP_feedback_phi":phi,"RCP_initial_rate_Mbps":R0/1e6,
                     "RCP_updated_rate_Mbps":R1/1e6,"RCP_update_multiplier":multiplier})
    save_csv("task4_xcp_rcp.csv",rows)
    plot_line([r["scenario"] for r in rows],
              {"XCP aggregate feedback": [r["XCP_feedback_phi"]/1e6 for r in rows]},
              "Task 4 - XCP Aggregate Feedback", "Network scenario", "Feedback (scaled)",
              "task4_xcp_feedback.png")
    plot_line([r["scenario"] for r in rows],
              {"RCP initial rate":[r["RCP_initial_rate_Mbps"] for r in rows],
               "RCP updated rate":[r["RCP_updated_rate_Mbps"] for r in rows]},
              "Task 4 - RCP Rate Adaptation", "Network scenario", "Per-flow rate (Mbps)",
              "task4_rcp_rate.png")
    return rows

# =========================
# TASK 5: DNS + HTTP
# =========================
def task5():
    dns_rows=[]
    for h in [0.30,0.50,0.75,0.95]:
        latency=h*2+(1-h)*60
        dns_rows.append({"cache_hit_ratio":h,"dns_expected_latency_ms":latency})
    save_csv("task5_dns_latency.csv",dns_rows)
    # Explicit illustrative assumptions: one RTT for request/response; handshake costs differ.
    # These are modeling assumptions, not supplied fixed values in the assignment.
    objects_kb=[10,100,1024,10240]
    protocols={"HTTP/1.1":{"cold_rtt":3,"reuse_rtt":1},
               "HTTP/2":{"cold_rtt":3,"reuse_rtt":1},
               "HTTP/3":{"cold_rtt":2,"reuse_rtt":1}}
    effective_mbps=50.0
    rows=[]
    for proto,handshakes in protocols.items():
        for size_kb in objects_kb:
            transfer_ms=size_kb*8/(effective_mbps*1000)*1000
            for conn,roundtrips in handshakes.items():
                rows.append({"protocol":proto,"connection":conn,"object_size_KB":size_kb,
                             "assumed_rtt_count":roundtrips,"assumed_RTT_ms":RTT_MS,
                             "assumed_effective_throughput_Mbps":effective_mbps,
                             "estimated_response_time_ms":roundtrips*RTT_MS+transfer_ms})
    save_csv("task5_http_response_time.csv",rows)
    return dns_rows

# =========================
# TASK 6: CACHE + SERVICE SELECTION
# =========================
def mm1_response_ms(rtt_ms, mu, lam):
    if lam >= mu: return float("inf")
    return rtt_ms + 1000/(mu-lam)

def task6():
    edge_mu, edge_lam = 500, 400
    cloud_mu, cloud_lam = 1000, 600
    extra=80
    cases=[
        ("Before extra requests",edge_lam,cloud_lam),
        ("All extra to edge",edge_lam+extra,cloud_lam),
        ("All extra to cloud",edge_lam,cloud_lam+extra),
    ]
    rows=[]
    for name,le,lc in cases:
        rows.append({"case":name,"edge_lambda_req_s":le,"cloud_lambda_req_s":lc,
                     "edge_response_ms":mm1_response_ms(10,edge_mu,le),
                     "cloud_response_ms":mm1_response_ms(60,cloud_mu,lc)})
    save_csv("task6_server_cases.csv",rows)
    # Split 80 new requests/s to minimize weighted average response time.
    split=[]
    for to_edge in range(0,81):
        le=edge_lam+to_edge; lc=cloud_lam+(extra-to_edge)
        te=mm1_response_ms(10,edge_mu,le)
        tc=mm1_response_ms(60,cloud_mu,lc)
        avg=(to_edge*te+(extra-to_edge)*tc)/extra
        split.append({"additional_to_edge":to_edge,"additional_to_cloud":extra-to_edge,
                      "edge_response_ms":te,"cloud_response_ms":tc,
                      "weighted_average_response_ms":avg})
    save_csv("task6_optimal_split.csv",split)
    best=min(split,key=lambda r:r["weighted_average_response_ms"])
    # Cache origin-load illustration
    cache_rows=[]
    for h in [0.30,0.50,0.75,0.95]:
        cache_rows.append({"cache_hit_ratio":h,"request_rate":extra,
                           "origin_request_rate":extra*(1-h)})
    save_csv("task6_cache_origin_load.csv",cache_rows)
    return rows,best

# =========================
# TASK 7: QoE PROXY
# =========================
def task7():
    # Four education indicators. Scores are illustrative normalized proxies:
    # startup delay (lower better), rebuffering (lower better), video quality, availability.
    scenarios=[
        ("Normal",40,0.5,4.0,0.999),
        ("Congestion",120,4.0,2.0,0.98),
        ("Severe congestion",250,12.0,0.5,0.90)
    ]
    # weights sum to 1; chosen for Education and explicitly documented as assumptions.
    weights={"startup_delay":0.20,"rebuffering":0.35,"video_quality":0.25,"continuity":0.20}
    rows=[]
    for name,startup,rebuff,quality,continuity in scenarios:
        s_start=max(0,min(1,1-startup/300))
        s_rebuff=max(0,min(1,1-rebuff/15))
        s_quality=max(0,min(1,quality/8))
        s_cont=max(0,min(1,continuity))
        score=(weights["startup_delay"]*s_start+
               weights["rebuffering"]*s_rebuff+
               weights["video_quality"]*s_quality+
               weights["continuity"]*s_cont)
        rows.append({"scenario":name,"startup_delay_ms":startup,"rebuffering_s":rebuff,
                     "video_quality_Mbps":quality,"continuity":continuity,
                     "startup_score":s_start,"rebuffering_score":s_rebuff,
                     "video_quality_score":s_quality,"continuity_score":s_cont,
                     "composite_QoE_0_to_1":score,"composite_QoE_percent":score*100})
    save_csv("task7_qoe_score.csv",rows)
    plot_bar([r["scenario"] for r in rows],[r["composite_QoE_percent"] for r in rows],
             "Task 7 - Education Composite QoE Proxy","QoE score (%)","task7_qoe.png")
    return rows

# =========================
# TASK 8: ADAPTIVE BITRATE
# =========================
def choose_bitrate(capacity, buffer, mode, previous_capacity=None):
    if mode=="fixed2": return 2.0
    if mode=="fixed4": return 4.0
    if mode=="throughput":
        estimate=capacity if previous_capacity is None else previous_capacity
        allowed=0.8*estimate
        choices=[r for r in VIDEO_BITRATES if r<=allowed]
        return max(choices) if choices else min(VIDEO_BITRATES)
    # Buffer-aware heuristic: reduce quality at low buffer, permit higher quality at high buffer.
    allowed=capacity*(0.50 if buffer<6 else 0.65 if buffer<12 else 0.80)
    choices=[r for r in VIDEO_BITRATES if r<=allowed]
    return max(choices) if choices else min(VIDEO_BITRATES)

def simulate_abr(mode):
    buffer=INITIAL_BUFFER_S
    rows=[]
    prev_capacity=None
    for idx,capacity in enumerate(THROUGHPUT_TRACE, start=1):
        bitrate=choose_bitrate(capacity,buffer,mode,prev_capacity)
        download_s=(bitrate*VIDEO_SEGMENT_S)/capacity
        stall=max(0.0,download_s-buffer)
        buffer=max(0.0,buffer-download_s)+VIDEO_SEGMENT_S
        rows.append({"segment":idx,"available_throughput_Mbps":capacity,
                     "selected_bitrate_Mbps":bitrate,"download_time_s":download_s,
                     "buffer_after_download_s":buffer,"rebuffering_s":stall})
        prev_capacity=capacity
    return rows

def task8():
    modes={"Fixed 2 Mbps":"fixed2","Fixed 4 Mbps":"fixed4",
           "Throughput-based ABR":"throughput","Buffer-aware ABR":"buffer"}
    all_rows=[]; summary=[]
    for label,mode in modes.items():
        rows=simulate_abr(mode)
        for r in rows: r["method"]=label; all_rows.append(r)
        bitrates=[r["selected_bitrate_Mbps"] for r in rows]
        stalls=[r["rebuffering_s"] for r in rows]
        switches=sum(1 for i in range(1,len(bitrates)) if bitrates[i]!=bitrates[i-1])
        # Exercise QoE proxy: sum quality reward minus rebuffer penalty and switching penalty.
        qoe=sum(bitrates)-4*sum(stalls)-0.5*switches
        summary.append({"method":label,"average_bitrate_Mbps":float(np.mean(bitrates)),
                        "total_rebuffering_s":sum(stalls),"quality_switches":switches,
                        "illustrative_QoE_objective":qoe})
    save_csv("task8_abr_segments.csv",all_rows)
    save_csv("task8_abr_summary.csv",summary)
    plt.figure(figsize=(9,5))
    for label in modes:
        sub=[r for r in all_rows if r["method"]==label]
        plt.plot([r["segment"] for r in sub],[r["selected_bitrate_Mbps"] for r in sub],
                 marker="o",label=label)
    plt.title("Task 8 - Adaptive Bitrate Selection")
    plt.xlabel("Video segment"); plt.ylabel("Selected bitrate (Mbps)")
    plt.grid(True,alpha=.3); plt.legend(); plt.tight_layout()
    plt.savefig(OUT/"task8_abr_bitrate.png",dpi=160); plt.close()
    return summary

# =========================
# TASK 9: CROSS-LAYER MATRIX
# =========================
def task9():
    # Simplified comparative scenario scoring, not a packet-level implementation of protocols.
    configs=[
        ("S1 Baseline","TCP AIMD + DropTail","Fixed application"),
        ("S2 Transport optimization","TCP AIMD + RED","Fixed application"),
        ("S3 Application optimization","TCP AIMD + DropTail","Adaptive + caching"),
        ("S4 Joint optimization","TCP AIMD + RED","Adaptive + intelligent service selection"),
        ("S5 Explicit feedback","XCP","Adaptive + caching"),
        ("S6 Rate-based intelligence","RCP","Predictive adaptation"),
    ]
    stress=[
        ("Normal",1.0,1.0),("Traffic surge",1.5,1.0),
        ("Capacity degradation",1.0,0.6),("High latency",1.0,2.0),
        ("Cache degradation",1.0,1.0),("Server overload",1.0,1.0),
        ("Recovery",1.0,1.0)
    ]
    rows=[]
    for sname,transport,app in configs:
        for cname,traffic_factor,capacity_factor in stress:
            rho=(TOTAL_MBPS*traffic_factor)/(C_MBPS*capacity_factor)
            # heuristic score effects, clearly labeled as comparative planning assumptions
            base=82.0
            if "RED" in transport: base+=4
            if transport=="XCP": base+=5
            if transport=="RCP": base+=4
            if "Adaptive" in app or "Predictive" in app: base+=5
            if "Joint" in sname: base+=3
            if cname=="Traffic surge": base-=min(35,max(0,(rho-0.85)*45))
            elif cname=="Capacity degradation": base-=min(40,max(0,(rho-0.85)*50))
            elif cname=="High latency": base-=8
            elif cname=="Cache degradation" and ("caching" in app or "selection" in app): base-=5
            elif cname=="Server overload": base-=7
            elif cname=="Recovery": base+=3
            score=max(0,min(100,base))
            rows.append({"configuration":sname,"transport":transport,"application":app,
                         "network_condition":cname,"offered_load_Mbps":TOTAL_MBPS*traffic_factor,
                         "capacity_Mbps":C_MBPS*capacity_factor,
                         "utilization_if_no_control":rho,"illustrative_comparative_score":score})
    save_csv("task9_cross_layer_matrix.csv",rows)
    # Mean score across stress cases
    agg=[]
    for name,_,_ in configs:
        vals=[r["illustrative_comparative_score"] for r in rows if r["configuration"]==name]
        agg.append({"configuration":name,"mean_score_across_conditions":float(np.mean(vals))})
    save_csv("task9_configuration_summary.csv",agg)
    plot_bar([r["configuration"] for r in agg],[r["mean_score_across_conditions"] for r in agg],
             "Task 9 - Cross-Layer Comparative Planning Score","Mean score (0-100)",
             "task9_cross_layer.png")
    return agg

def main():
    print("\n=== CASE 4: EDUCATION - INTELLIGENT DIGITAL LEARNING ===")
    print("Running Tasks 1-9. Results will be saved in:", OUT.resolve())
    t1=task1(); t2=task2(); task3(); t4=task4(); task5()
    t6,best=task6(); t7=task7(); t8=task8(); t9=task9()
    print("\n--- QUICK SUMMARY ---")
    print(f"Initial utilization: {TOTAL_MBPS/C_MBPS*100:.2f}%")
    print(f"Traffic at +50%: {TOTAL_MBPS*1.5:.1f} Mbps (capacity {C_MBPS:.1f} Mbps)")
    print(f"Traffic at +100%: {TOTAL_MBPS*2:.1f} Mbps (capacity {C_MBPS:.1f} Mbps)")
    print("Best request split from grid search:",
          best["additional_to_edge"], "req/s to Edge and",
          best["additional_to_cloud"], "req/s to Cloud")
    print("QoE proxy (normal):", round(t7[0]["composite_QoE_percent"],2), "%")
    print("ABR summary:")
    for row in t8:
        print(" ",row["method"],"| avg bitrate:",round(row["average_bitrate_Mbps"],2),
              "Mbps | rebuffering:",round(row["total_rebuffering_s"],2),"s")
    print("\nCompleted. Open the outputs folder for CSV datasets and PNG graphs.")
    print("IMPORTANT: see README.md for assumptions and model limitations.")

if __name__ == "__main__":
    main()
