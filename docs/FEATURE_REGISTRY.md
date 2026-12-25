# Feature registry

Inputs are float32 at inference. B, F and A mean binary, family and anomaly. A dash denotes a screened candidate. See [input rules](INFERENCE.md) for validation, units, imputation, transformations and scope risks.

| Key | Source or formula | Unit | Models |
|---|---|---|---|
| duration_s | Flow Duration / 1e6 | s | FA |
| fwd_packets | Total Fwd Packets | count | BA |
| bwd_packets | Total Backward Packets | count | BFA |
| fwd_bytes | Total Length of Fwd Packets | bytes | BFA |
| bwd_bytes | Total Length of Bwd Packets | bytes | BA |
| fwd_max | Fwd Packet Length Max | bytes | BFA |
| bwd_max | Bwd Packet Length Max | bytes | BFA |
| fwd_mean | Fwd Packet Length Mean | bytes | A |
| bwd_mean | Bwd Packet Length Mean | bytes | BFA |
| fwd_std | Fwd Packet Length Std | bytes | BA |
| bwd_std | Bwd Packet Length Std | bytes | BA |
| iat_mean | Flow IAT Mean | us | BA |
| iat_std | Flow IAT Std | us | BFA |
| iat_max | Flow IAT Max | us | BFA |
| syn | SYN Flag Count | count | A |
| ack | ACK Flag Count | count | BFA |
| fin | FIN Flag Count | count | A |
| psh | PSH Flag Count | count | BFA |
| fwd_min | Fwd Packet Length Min | bytes | A |
| bwd_min | Bwd Packet Length Min | bytes | BA |
| length_mean | Packet Length Mean | bytes | BFA |
| length_std | Packet Length Std | bytes | BA |
| fwd_iat | Fwd IAT Mean | us | BFA |
| bwd_iat | Bwd IAT Mean | us | A |
| active_mean | Active Mean | us | A |
| idle_mean | Idle Mean | us | FA |
| fwd_iat_std | Fwd IAT Std | us | BFA |
| bwd_iat_std | Bwd IAT Std | us | A |
| rst | RST Flag Count | count | A |
| urg | URG Flag Count | count | BFA |
| total_packets | forward + backward packets | count | B |
| total_bytes | forward + backward bytes | bytes | B |
| packet_ratio | forward / total packets | ratio | BF |
| byte_ratio | forward / total bytes | ratio | BF |
| avg_bytes | total bytes / total packets | bytes/packet | BF |
| pps | total packets / duration_s | packets/s | - |
| bps | total bytes / duration_s | bytes/s | - |
| proto_tcp | Indicator for proto tcp | indicator | B |
| proto_udp | Indicator for proto udp | indicator | B |
| proto_icmp | Indicator for proto icmp | indicator | - |
| proto_other | Indicator for proto other | indicator | - |
| svc_web | Indicator for svc web | indicator | BF |
| svc_remote | Indicator for svc remote | indicator | F |
| svc_transfer | Indicator for svc transfer | indicator | F |
| svc_mail | Indicator for svc mail | indicator | - |
| svc_database | Indicator for svc database | indicator | - |
| svc_dns | Indicator for svc dns | indicator | B |
| svc_sharing | Indicator for svc sharing | indicator | - |
| svc_management | Indicator for svc management | indicator | - |
| svc_time | Indicator for svc time | indicator | - |
| svc_other | Indicator for svc other | indicator | BF |
| svc_ambiguous | Indicator for svc ambiguous | indicator | - |
| svc_na | Indicator for svc na | indicator | - |
| dir_request | Indicator for dir request | indicator | BF |
| dir_response | Indicator for dir response | indicator | B |
| dir_ambiguous | Indicator for dir ambiguous | indicator | - |
| dir_unknown | Indicator for dir unknown | indicator | BF |
| dir_na | Indicator for dir na | indicator | - |
| band_system | Indicator for band system | indicator | B |
| band_user | Indicator for band user | indicator | B |
| band_dynamic | Indicator for band dynamic | indicator | B |
| band_na | Indicator for band na | indicator | - |
| src_scope_private | Indicator for src scope private | indicator | B |
| src_scope_global | Indicator for src scope global | indicator | B |
| src_scope_special | Indicator for src scope special | indicator | - |
| dst_scope_private | Indicator for dst scope private | indicator | B |
| dst_scope_global | Indicator for dst scope global | indicator | B |
| dst_scope_special | Indicator for dst scope special | indicator | - |
| source_starts_1m | starts by source in prior 1 complete min | count | A |
| source_hosts_1m | distinct destinations by source in prior 1 complete min | count | A |
| source_ports_1m | distinct destination ports by source in prior 1 complete min | count | A |
| dest_starts_1m | starts by destination in prior 1 complete min | count | A |
| dest_sources_1m | distinct sources by destination in prior 1 complete min | count | A |
| pair_starts_1m | starts by ordered pair in prior 1 complete min | count | A |
| pair_ports_1m | distinct destination ports by pair in prior 1 complete min | count | A |
| service_starts_1m | starts by destination and port in prior 1 complete min | count | A |
| host_diversity_1m | source_hosts / max(source_starts,1) in prior 1 complete min | ratio | A |
| port_diversity_1m | source_ports / max(source_starts,1) in prior 1 complete min | ratio | A |
| source_starts_5m | starts by source in prior 5 complete min | count | A |
| source_hosts_5m | distinct destinations by source in prior 5 complete min | count | A |
| source_ports_5m | distinct destination ports by source in prior 5 complete min | count | A |
| dest_starts_5m | starts by destination in prior 5 complete min | count | A |
| dest_sources_5m | distinct sources by destination in prior 5 complete min | count | A |
| pair_starts_5m | starts by ordered pair in prior 5 complete min | count | A |
| pair_ports_5m | distinct destination ports by pair in prior 5 complete min | count | A |
| service_starts_5m | starts by destination and port in prior 5 complete min | count | A |
| host_diversity_5m | source_hosts / max(source_starts,1) in prior 5 complete min | ratio | A |
| port_diversity_5m | source_ports / max(source_starts,1) in prior 5 complete min | ratio | A |
| source_starts_10m | starts by source in prior 10 complete min | count | A |
| source_hosts_10m | distinct destinations by source in prior 10 complete min | count | A |
| source_ports_10m | distinct destination ports by source in prior 10 complete min | count | A |
| dest_starts_10m | starts by destination in prior 10 complete min | count | A |
| dest_sources_10m | distinct sources by destination in prior 10 complete min | count | A |
| pair_starts_10m | starts by ordered pair in prior 10 complete min | count | A |
| pair_ports_10m | distinct destination ports by pair in prior 10 complete min | count | A |
| service_starts_10m | starts by destination and port in prior 10 complete min | count | A |
| host_diversity_10m | source_hosts / max(source_starts,1) in prior 10 complete min | ratio | A |
| port_diversity_10m | source_ports / max(source_starts,1) in prior 10 complete min | ratio | A |
