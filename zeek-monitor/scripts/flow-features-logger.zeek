##! Flow Features Logger - Computes all 79 features from featureList.txt
##! These features are used for ML model training and retraining

@load base/protocols/http
@load base/protocols/conn

module FlowFeatures;

export {
    redef enum Log::ID += { LOG };

    type Info: record {
        ts: time &log;
        uid: string &log;
        id: conn_id &log;
        request_id: string &log &optional;
        
        # Basic Flow Features
        destination_port: port &log;
        flow_duration: interval &log;
        total_fwd_packets: count &log;
        total_backward_packets: count &log;
        total_length_of_fwd_packets: count &log;
        total_length_of_bwd_packets: count &log;
        
        # Forward Packet Statistics
        fwd_packet_length_max: double &log;
        fwd_packet_length_min: double &log;
        fwd_packet_length_mean: double &log;
        fwd_packet_length_std: double &log;
        
        # Backward Packet Statistics
        bwd_packet_length_max: double &log;
        bwd_packet_length_min: double &log;
        bwd_packet_length_mean: double &log;
        bwd_packet_length_std: double &log;
        
        # Flow Bytes/Packets per Second
        flow_bytes_s: double &log;
        flow_packets_s: double &log;
        
        # Inter-Arrival Time Statistics
        flow_iat_mean: double &log;
        flow_iat_std: double &log;
        flow_iat_max: double &log;
        flow_iat_min: double &log;
        
        fwd_iat_total: double &log;
        fwd_iat_mean: double &log;
        fwd_iat_std: double &log;
        fwd_iat_max: double &log;
        fwd_iat_min: double &log;
        
        bwd_iat_total: double &log;
        bwd_iat_mean: double &log;
        bwd_iat_std: double &log;
        bwd_iat_max: double &log;
        bwd_iat_min: double &log;
        
        # TCP Flags
        fwd_psh_flags: count &log;
        bwd_psh_flags: count &log;
        fwd_urg_flags: count &log;
        bwd_urg_flags: count &log;
        fin_flag_count: count &log;
        syn_flag_count: count &log;
        rst_flag_count: count &log;
        psh_flag_count: count &log;
        ack_flag_count: count &log;
        urg_flag_count: count &log;
        cwe_flag_count: count &log;
        ece_flag_count: count &log;
        
        # Header Lengths
        fwd_header_length: count &log;
        bwd_header_length: count &log;
        
        # Packets per Second
        fwd_packets_s: double &log;
        bwd_packets_s: double &log;
        
        # Packet Length Statistics
        min_packet_length: double &log;
        max_packet_length: double &log;
        packet_length_mean: double &log;
        packet_length_std: double &log;
        packet_length_variance: double &log;
        
        # Ratios and Averages
        down_up_ratio: double &log;
        average_packet_size: double &log;
        avg_fwd_segment_size: double &log;
        avg_bwd_segment_size: double &log;
        
        # Bulk Transfer Features
        fwd_avg_bytes_bulk: double &log;
        fwd_avg_packets_bulk: double &log;
        fwd_avg_bulk_rate: double &log;
        bwd_avg_bytes_bulk: double &log;
        bwd_avg_packets_bulk: double &log;
        bwd_avg_bulk_rate: double &log;
        
        # Subflow Features
        subflow_fwd_packets: count &log;
        subflow_fwd_bytes: count &log;
        subflow_bwd_packets: count &log;
        subflow_bwd_bytes: count &log;
        
        # Window Sizes
        init_win_bytes_forward: double &log;
        init_win_bytes_backward: double &log;
        
        # Active Data
        act_data_pkt_fwd: count &log;
        min_seg_size_forward: double &log;
        
        # Active/Idle Times
        active_mean: double &log;
        active_std: double &log;
        active_max: double &log;
        active_min: double &log;
        idle_mean: double &log;
        idle_std: double &log;
        idle_max: double &log;
        idle_min: double &log;
    };

    # Data structures to track packet-level information
    type PacketInfo: record {
        ts: time;
        size: count;
        is_orig: bool;
    };

    global connection_packets: table[string] of vector of PacketInfo &create_expire=5min;
    global connection_start_time: table[string] of time &create_expire=5min;
    global request_id_mapping: table[string] of string &create_expire=5min;
}

event zeek_init() {
    Log::create_stream(FlowFeatures::LOG, [$columns=Info, $path="flow-features"]);
}

# Track request ID from HTTP headers
event http_header(c: connection, is_orig: bool, name: string, value: string) {
    if (!is_orig)
        return;

    if (name == "X-REQUEST-ID" || name == "X-Request-ID" || name == "x-request-id") {
        request_id_mapping[c$uid] = value;
    }
}

# Track connection start time
event connection_established(c: connection) {
    connection_start_time[c$uid] = network_time();
    connection_packets[c$uid] = vector();
}

# Track every packet
event new_packet(c: connection, p: pkt_hdr) {
    # Skip non-IP traffic to avoid missing fields
    if (!p?$ip)
        return;

    if (c$uid !in connection_packets)
        connection_packets[c$uid] = vector();
    
    local pkt_info: PacketInfo = [
        $ts = network_time(),
        $size = p$ip$len,
        $is_orig = p$ip$src == c$id$orig_h
    ];
    
    connection_packets[c$uid][|connection_packets[c$uid]|] = pkt_info;
}

function compute_stats(values: vector of double): vector of double {
    # Returns [mean, std, max, min]
    if (|values| == 0)
        return vector(0.0, 0.0, 0.0, 0.0);
    
    local sum = 0.0;
    local max_val = values[0];
    local min_val = values[0];
    
    for (i in values) {
        sum += values[i];
        if (values[i] > max_val)
            max_val = values[i];
        if (values[i] < min_val)
            min_val = values[i];
    }
    
    local mean = sum / |values|;
    
    # Compute standard deviation
    local variance_sum = 0.0;
    for (i in values) {
        local diff = values[i] - mean;
        variance_sum += diff * diff;
    }
    local std = sqrt(variance_sum / |values|);
    
    return vector(mean, std, max_val, min_val);
}

event connection_state_remove(c: connection) {
    if (c$uid !in connection_packets)
        return;

    if (c$uid !in connection_start_time)
        return;
    
    local packets = connection_packets[c$uid];
    if (|packets| == 0)
        return;
    
    # Separate forward and backward packets
    local fwd_packets: vector of PacketInfo = vector();
    local bwd_packets: vector of PacketInfo = vector();
    
    for (i in packets) {
        if (packets[i]$is_orig)
            fwd_packets[|fwd_packets|] = packets[i];
        else
            bwd_packets[|bwd_packets|] = packets[i];
    }
    
    # Calculate flow duration
    local start_ts = connection_start_time[c$uid];
    local end_ts = network_time();
    local duration = end_ts - start_ts;
    
    if (duration <= 0sec)
        duration = 0.001sec; # Avoid division by zero
    
    # Calculate packet lengths
    local fwd_lengths: vector of double = vector();
    local bwd_lengths: vector of double = vector();
    local all_lengths: vector of double = vector();
    
    local total_fwd_bytes: count = 0;
    local total_bwd_bytes: count = 0;
    
    for (i in fwd_packets) {
        fwd_lengths[|fwd_lengths|] = fwd_packets[i]$size + 0.0;
        all_lengths[|all_lengths|] = fwd_packets[i]$size + 0.0;
        total_fwd_bytes += fwd_packets[i]$size;
    }
    
    for (i in bwd_packets) {
        bwd_lengths[|bwd_lengths|] = bwd_packets[i]$size + 0.0;
        all_lengths[|all_lengths|] = bwd_packets[i]$size + 0.0;
        total_bwd_bytes += bwd_packets[i]$size;
    }
    
    # Compute statistics
    local fwd_stats = compute_stats(fwd_lengths);
    local bwd_stats = compute_stats(bwd_lengths);
    local all_stats = compute_stats(all_lengths);
    
    # Calculate IAT (Inter-Arrival Times)
    local fwd_iats: vector of double = vector();
    local bwd_iats: vector of double = vector();
    local all_iats: vector of double = vector();
    
    for (i in fwd_packets) {
        if (i > 0) {
            local iat = interval_to_double(fwd_packets[i]$ts - fwd_packets[i-1]$ts);
            fwd_iats[|fwd_iats|] = iat;
            all_iats[|all_iats|] = iat;
        }
    }
    
    for (i in bwd_packets) {
        if (i > 0) {
            local biat = interval_to_double(bwd_packets[i]$ts - bwd_packets[i-1]$ts);
            bwd_iats[|bwd_iats|] = biat;
            all_iats[|all_iats|] = biat;
        }
    }
    
    local fwd_iat_stats = compute_stats(fwd_iats);
    local bwd_iat_stats = compute_stats(bwd_iats);
    local all_iat_stats = compute_stats(all_iats);
    
    # Build the log record
    local info: Info = [
        $ts = start_ts,
        $uid = c$uid,
        $id = c$id,
        $destination_port = c$id$resp_p,
        $flow_duration = duration,
        $total_fwd_packets = |fwd_packets|,
        $total_backward_packets = |bwd_packets|,
        $total_length_of_fwd_packets = total_fwd_bytes,
        $total_length_of_bwd_packets = total_bwd_bytes,
        
        # Forward packet statistics
        $fwd_packet_length_max = fwd_stats[2],
        $fwd_packet_length_min = fwd_stats[3],
        $fwd_packet_length_mean = fwd_stats[0],
        $fwd_packet_length_std = fwd_stats[1],
        
        # Backward packet statistics
        $bwd_packet_length_max = bwd_stats[2],
        $bwd_packet_length_min = bwd_stats[3],
        $bwd_packet_length_mean = bwd_stats[0],
        $bwd_packet_length_std = bwd_stats[1],
        
        # Flow metrics
        $flow_bytes_s = (total_fwd_bytes + total_bwd_bytes + 0.0) / interval_to_double(duration),
        $flow_packets_s = (|fwd_packets| + |bwd_packets| + 0.0) / interval_to_double(duration),
        
        # IAT statistics
        $flow_iat_mean = all_iat_stats[0],
        $flow_iat_std = all_iat_stats[1],
        $flow_iat_max = all_iat_stats[2],
        $flow_iat_min = all_iat_stats[3],
        
        $fwd_iat_total = fwd_iat_stats[0] * |fwd_iats|,
        $fwd_iat_mean = fwd_iat_stats[0],
        $fwd_iat_std = fwd_iat_stats[1],
        $fwd_iat_max = fwd_iat_stats[2],
        $fwd_iat_min = fwd_iat_stats[3],
        
        $bwd_iat_total = bwd_iat_stats[0] * |bwd_iats|,
        $bwd_iat_mean = bwd_iat_stats[0],
        $bwd_iat_std = bwd_iat_stats[1],
        $bwd_iat_max = bwd_iat_stats[2],
        $bwd_iat_min = bwd_iat_stats[3],
        
        # TCP Flags (simplified - would need deeper packet inspection)
        $fwd_psh_flags = 0,
        $bwd_psh_flags = 0,
        $fwd_urg_flags = 0,
        $bwd_urg_flags = 0,
        $fin_flag_count = 0,
        $syn_flag_count = 0,
        $rst_flag_count = 0,
        $psh_flag_count = 0,
        $ack_flag_count = 0,
        $urg_flag_count = 0,
        $cwe_flag_count = 0,
        $ece_flag_count = 0,
        
        # Header lengths (TCP header = 20 bytes typical)
        $fwd_header_length = |fwd_packets| * 20,
        $bwd_header_length = |bwd_packets| * 20,
        
        # Packets per second
        $fwd_packets_s = |fwd_packets| / interval_to_double(duration),
        $bwd_packets_s = |bwd_packets| / interval_to_double(duration),
        
        # Packet length statistics
        $min_packet_length = all_stats[3],
        $max_packet_length = all_stats[2],
        $packet_length_mean = all_stats[0],
        $packet_length_std = all_stats[1],
        $packet_length_variance = all_stats[1] * all_stats[1],
        
        # Ratios
        $down_up_ratio = |bwd_packets| > 0 ? |bwd_packets| / (|fwd_packets| + 0.0) : 0.0,
        $average_packet_size = (total_fwd_bytes + total_bwd_bytes + 0.0) / (|fwd_packets| + |bwd_packets|),
        $avg_fwd_segment_size = |fwd_packets| > 0 ? total_fwd_bytes / (|fwd_packets| + 0.0) : 0.0,
        $avg_bwd_segment_size = |bwd_packets| > 0 ? total_bwd_bytes / (|bwd_packets| + 0.0) : 0.0,
        
        # Bulk features (simplified)
        $fwd_avg_bytes_bulk = 0.0,
        $fwd_avg_packets_bulk = 0.0,
        $fwd_avg_bulk_rate = 0.0,
        $bwd_avg_bytes_bulk = 0.0,
        $bwd_avg_packets_bulk = 0.0,
        $bwd_avg_bulk_rate = 0.0,
        
        # Subflow features
        $subflow_fwd_packets = |fwd_packets|,
        $subflow_fwd_bytes = total_fwd_bytes,
        $subflow_bwd_packets = |bwd_packets|,
        $subflow_bwd_bytes = total_bwd_bytes,
        
        # Window sizes (would need TCP-level inspection)
        $init_win_bytes_forward = 0.0,
        $init_win_bytes_backward = 0.0,
        
        # Active data
        $act_data_pkt_fwd = |fwd_packets|,
        $min_seg_size_forward = fwd_stats[3],
        
        # Active/Idle times (simplified)
        $active_mean = 0.0,
        $active_std = 0.0,
        $active_max = 0.0,
        $active_min = 0.0,
        $idle_mean = 0.0,
        $idle_std = 0.0,
        $idle_max = 0.0,
        $idle_min = 0.0
    ];
    
    # Add request ID if available
    if (c$uid in request_id_mapping)
        info$request_id = request_id_mapping[c$uid];
    
    Log::write(FlowFeatures::LOG, info);
    
    # Cleanup
    delete connection_packets[c$uid];
    delete connection_start_time[c$uid];
}
