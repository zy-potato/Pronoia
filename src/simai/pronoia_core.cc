// Pronoia in SimAI: every line the patches add that belongs to the algorithm, gathered here for reading.
// Generated from the patched sources by src/simai/make_core.py; the authoritative, deployable form is
// src/simai/patches/*.patch (ns-3-alibabacloud-e2e 2d84199, SimAI-Sender 8d4d801). This file is not compiled.
// Same structure in Python: src/reference/pronoia.py

// ==== 1. Per-QP state
// ns-3-alibabacloud/simulation/src/point-to-point/model/rdma-queue-pair.h, lines 93-104 after the patch
	struct {  // Pronoia (CC_MODE 12): one measurement batch and the state carried between batches
		uint64_t b0;           // send time of the packet before this batch (ns)
		uint64_t t_upd;        // time of the last rate update (ns)
		uint64_t una;          // snd_una when the previous ACK was handled
		uint64_t t_post;       // when a message was last posted to this QP while it had nothing left to send (ns)
		double p;              // EWMA of the ECN mark fraction
		uint32_t n, n_ecn;     // ACKs and ECN-echoing ACKs in this batch
		uint64_t wire;         // bytes acknowledged in this batch, as sent on the wire (payload + headers)
		uint64_t x1, x2, a1;   // send time of the first and last packet, arrival of the first ACK (ns)
		double y1, y2;         // queueing delay of the first and last packet (ns)
		double r_bar, rho_bar; // PronoiaFair 1: EWMA of r and rho (0 until the first batch)
	} pn;

// ==== 2. Prior table and Pronoia members (declarations)
// ns-3-alibabacloud/simulation/src/point-to-point/model/rdma-hw.h, lines 195-204 after the patch
	// prior: (sip, dip, sport) -> B, the bytes of the flow's wave into its receiver (this flow included; N S when the
	// wave is N flows of S bytes); filled by the frontend before flows start
	static std::map<std::tuple<uint32_t, uint32_t, uint16_t>, uint64_t> s_pnPrior;
	uint32_t m_pn_kmin, m_pn_kmax;  // ECN thresholds of the receiver's switch port (bytes)
	double m_pn_pmax;
	static FILE *s_pnTrace;  // PRONOIA_TRACE 1: per-batch trace of the control law (pronoia_trace.txt), else null
	uint32_t m_pn_wire;  // 1: whole data-packet header in the measured rate (stage 4); 0: the first patch's 44 B
	uint32_t m_pn_fair;  // fair-convergence candidates (Pronoia stage 3): 0 the law as designed, 1 (b), 2 (c)
	void HandleAckPronoia(Ptr<RdmaQueuePair> qp, Ptr<Packet> p, CustomHeader &ch);
	double PronoiaEcnCap(Ptr<RdmaQueuePair> qp, double f, double C);

// ==== 3. Start: rate from the prior, initial state (RdmaHw::AddQueuePair)
// ns-3-alibabacloud/simulation/src/point-to-point/model/rdma-hw.cc, lines 334-350 after the patch
	}else if (m_cc_mode == 12){
		// Pronoia: start at this flow's share of the wave's bytes into the receiver, C S / B (C / N for N equal flows),
		// so that the whole wave ends together at B / C; B = S (line rate) when the frontend gave no prior
		auto it = s_pnPrior.find(std::make_tuple(sip.Get(), dip.Get(), sport));
		double S = (double)size, B = (it == s_pnPrior.end() || it->second < size) ? S : (double)it->second;
		double R0 = std::min((double)m_bps.GetBitRate(), std::max((double)m_minRate.GetBitRate(), m_bps.GetBitRate() / (B / S)));
		qp->m_rate = DataRate((uint64_t)R0);
		uint64_t now = Simulator::Now().GetTimeStep();
		uint64_t gap = (uint64_t)((m_mtu + CustomHeader::GetStaticWholeHeaderSize() - (m_pn_wire ? 0 : 12)) * 8e9 / qp->m_rate.GetBitRate());
		qp->pn.b0 = now > gap ? now - gap : 0;  // the batch reference is one pacing gap before the first packet
		qp->pn.t_upd = now;
		qp->pn.una = qp->snd_una;
		qp->pn.p = 0;
		qp->pn.t_post = 0;
		qp->pn.n = qp->pn.n_ecn = 0;
		qp->pn.wire = 0;
		qp->pn.r_bar = qp->pn.rho_bar = 0;

// ==== 4. Persistent QP: a message posted to a QP that had sent everything (RdmaHw::PostMessage)
// ns-3-alibabacloud/simulation/src/point-to-point/model/rdma-hw.cc, lines 374-375 after the patch
	if (m_cc_mode == 12 && qp->snd_nxt >= qp->m_size)  // Pronoia: the QP had nothing left to send
		qp->pn.t_post = Simulator::Now().GetTimeStep();

// ==== 5. ACK dispatch (RdmaHw::ReceiveAck)
// ns-3-alibabacloud/simulation/src/point-to-point/model/rdma-hw.cc, lines 636-637 after the patch
	}else if (m_cc_mode == 12){
		HandleAckPronoia(qp, p, ch);

// ==== 6. The control law (RdmaHw::PronoiaEcnCap, RdmaHw::HandleAckPronoia)
// ns-3-alibabacloud/simulation/src/point-to-point/model/rdma-hw.cc, lines 1412-1526 after the patch
/******************************
 * Pronoia (CC_MODE 12). Notation follows Pronoia's design document:
 *   per batch (>= W of ACKs and >= 3 ACKs), from its first and last packet:
 *     d   = queueing delay of the last packet, capped by what the ECN marks can confirm
 *     rho = 1 + slope of the queueing delay        (aggregate arrival rate / C)
 *     r   = my send rate,  T = loop delay (first send of the batch -> now)
 *     u   = 1 - (d - D) / T, held at 1 while 0 < d <= D       (D = K_min / C, the target queue)
 *     R   = u * r / rho;  on an increase step (u >= 1, u >= rho): R >= current rate, + a*C per base loop
 *   Literature parameters: W = RTT0 / 2, 3 ACKs, a = 0.001 (OSCAR); g = 1/16 (DCTCP).
 *****************************/
static const double PN_W = 0.5, PN_A = 0.001, PN_G = 1.0 / 16;
static const uint32_t PN_N_MIN = 3;

// largest forward queueing delay (ns) the ECN marks can confirm: inverse of the RED curve (marks at dequeue)
double RdmaHw::PronoiaEcnCap(Ptr<RdmaQueuePair> qp, double f, double C){
	qp->pn.p += PN_G * (f - qp->pn.p);
	double p = (f >= m_pn_pmax) ? 1.0 : std::max(f, qp->pn.p);
	if (p >= m_pn_pmax)
		return 1e18;
	double kmin = m_pn_kmin * 8e9 / C, kmax = m_pn_kmax * 8e9 / C;
	return kmin + p / m_pn_pmax * (kmax - kmin);
}

void RdmaHw::HandleAckPronoia(Ptr<RdmaQueuePair> qp, Ptr<Packet> p, CustomHeader &ch){
	auto &s = qp->pn;
	uint64_t now = Simulator::Now().GetTimeStep();
	uint64_t ts = ch.ack.ih.ts;                                  // send time of the acknowledged packet
	double delay = std::max(0.0, (double)now - (double)ts - (double)qp->m_baseRtt);
	uint64_t acked = qp->snd_una > s.una ? qp->snd_una - s.una : 0;
	s.una = qp->snd_una;
	// header bytes of a data packet as GetNxtPacket builds it: PPP + IPv4 + UDP + SeqTs. PronoiaWire 1: PppHeader is
	// 14 B in this ns-3 (GetStaticWholeHeaderSize, 56 B in all); 0: the first patch's 44 B (r 0.29 % low at 4 KB)
	uint32_t hdr = CustomHeader::GetStaticWholeHeaderSize() - (m_pn_wire ? 0 : 12);
	if (m_pn_fair >= 4 && m_pn_fair != 8 && m_pn_fair != 10 && s.n == 0 && ts < s.t_upd){  // candidates 4-7, 9, 11, 12: a batch holds only packets sent
		s.b0 = std::max(s.b0, ts);                                // after the last rate update (one update per loop)
		return;
	}
	if (s.n == 0){
		s.x1 = ts; s.y1 = delay; s.a1 = now;
	}
	s.x2 = ts; s.y2 = delay;
	s.n++;
	s.n_ecn += (ch.ack.flags >> qbbHeader::FLAG_CNP) & 1;
	s.wire += acked + (acked + m_mtu - 1) / m_mtu * hdr;
	if ((double)(now - s.a1) < PN_W * qp->m_baseRtt || s.n < PN_N_MIN || s.x2 <= s.b0)
		return;

	double C = qp->m_max_rate.GetBitRate();
	// a message posted to a QP with nothing left to send (persistent QPs, FIX-025) leaves a send pause before this
	// batch: the reference is then one mean sending interval of the batch before its first packet
	if (s.t_post > s.b0 && s.x1 >= s.t_post && s.x2 > s.x1)
		s.b0 = s.x1 - (s.x2 - s.x1) / (s.n - 1);
	// 1. measure
	double cap = PronoiaEcnCap(qp, (double)s.n_ecn / s.n, C);
	double d = std::min(s.y2, cap);
	double r = s.wire * 8e9 / (double)(s.x2 - s.b0);
	double rho = (s.y1 > cap || s.y2 > cap || s.x2 <= s.x1) ? 1.0 : 1.0 + (d - s.y1) / (double)(s.x2 - s.x1);
	double D = m_pn_kmin * 8e9 / C;                              // target queue (ns)
	double pkt = (m_mtu + hdr) * 8e9 / C;                        // one packet (ns)
	if (m_pn_fair == 3 && std::fabs(d - s.y1) <= pkt)            // candidate (d): a change within one packet is not a measured slope
		rho = 1.0;
	rho = std::max(rho, r / C);
	double T = (double)(now - s.b0);
	// 2. decide the target load
	double u = (d > pkt && d <= D) ? 1.0 : 1.0 - (d - D) / T;
	if (m_pn_fair == 12){                                        // candidate 12: up to D the target is the share point D (1 - s),
		double Di = D * (1 - r / (rho * C));                    // both ways (no hold band); above D as before
		if (d <= D)
			u = 1.0 + (Di - d) / T;
	}
	if (m_pn_fair == 11){                                        // candidate 11: every queue below a flow's share point of
		double Di = D * (1 - r / (rho * C));                    // the band (the empty-queue probe included) is probed towards
		u = d < Di ? 1.0 + (Di - d) / T : (d <= D ? 1.0 : 1.0 - (d - D) / T);   // it; hold up to D; above D as before
	}
	if (m_pn_fair >= 7 && m_pn_fair <= 10 && d > pkt && d <= D){  // candidates 7-10: below its share's point D (1 - s)
		double Di = D * (1 - r / (rho * C));                    // of the band a flow keeps probing towards that point
		if (d < Di)
			u = 1.0 + (Di - d) / T;
	}
	if (m_pn_fair == 1){                                         // candidate (b): EWMA of r and rho, gain g
		if (s.rho_bar == 0){
			s.r_bar = r; s.rho_bar = rho;
		}else{
			s.r_bar += PN_G * (r - s.r_bar);
			s.rho_bar += PN_G * (rho - s.rho_bar);
		}
	}
	// 3. set the rate
	double ai = PN_A * C * std::min((double)(now - s.t_upd), T) / ((1 + PN_W) * qp->m_baseRtt);  // a C per loop
	if (m_pn_fair >= 9)                                          // candidates 9-12: no additive term (the share point equalizes)
		ai = 0;
	if (m_pn_fair == 6)                                          // candidate 6: one packet per loop (TCP/DCTCP additive increase)
		ai = (m_mtu + hdr) * 8e9 / ((1 + PN_W) * qp->m_baseRtt) * std::min((double)(now - s.t_upd), T) / ((1 + PN_W) * qp->m_baseRtt);
	double R = u * r / rho;
	if (u >= std::max(1.0, rho))
		R = std::max((double)qp->m_rate.GetBitRate(), R) + ai;
	else if (m_pn_fair == 1)
		R = u * s.r_bar / s.rho_bar;
	else if (m_pn_fair == 2 || m_pn_fair == 5)                   // candidate (c): a C on every update (OSCAR Alg. 2 line 11)
		R += ai;
	R = std::min(C, std::max((double)m_minRate.GetBitRate(), R));
	if (s_pnTrace){  // PRONOIA_TRACE 1: one line per batch (diagnosis only; writes nothing back into the simulation)
		double rho_raw = s.x2 > s.x1 ? 1.0 + (s.y2 - s.y1) / (double)(s.x2 - s.x1) : 1.0;
		int br = u >= std::max(1.0, rho) ? 1 : 0;
		std::lock_guard<std::mutex> lk(s_pnTraceMutex);
		fprintf(s_pnTrace, "%lu %u %u %u %u %u %lu %.1f %lu %.1f %lu %.1f %.1f %.6g %.6f %.6f %.1f %.6f %d %.6g %.6g %.6f %.6g\n",
			now, m_node->GetId(), qp->dip.Get(), qp->sport, s.n, s.n_ecn, s.x1, s.y1, s.x2, s.y2, s.b0, cap > 1e17 ? -1.0 : cap, d,
			r, rho_raw, rho, T, u, br, (double)qp->m_rate.GetBitRate(), R, s.p, ai);
	}
	ChangeRate(qp, DataRate((uint64_t)R));

	s.t_upd = now;
	s.b0 = s.x2;
	s.n = s.n_ecn = 0;
	s.wire = 0;

// ==== 7. Frontend: echo send timestamps in ACKs (as TIMELY)
// astra-sim-alibabacloud/astra-sim/network_frontend/ns3/common.h, lines 908-908 after the patch
  if (cc_mode == 7 || cc_mode == 12)  // Pronoia (12) also needs the send timestamp echoed in ACKs

// ==== 8. Frontend: ECN configuration of the receiver's switch port and the PRONOIA_* keys -> RdmaHw
// astra-sim-alibabacloud/astra-sim/network_frontend/ns3/common.h, lines 1217-1231 after the patch
      if (cc_mode == 12) {  // Pronoia: ECN config of a switch port at the NIC rate (the receiver's downlink)
        if (!rate2kmin.count(nic_rate) || !rate2kmax.count(nic_rate) || !rate2pmax.count(nic_rate)) {
          std::cerr << "CC_MODE 12 (Pronoia): KMIN_MAP/KMAX_MAP/PMAX_MAP have no entry for the NIC rate " << nic_rate << std::endl;
          exit(1);
        }
        if (l2_ack_interval != 1) {
          std::cerr << "CC_MODE 12 (Pronoia) needs L2_ACK_INTERVAL 1: the ACK echoes only the ECN mark of the packet it acknowledges" << std::endl;
          exit(1);
        }
        rdmaHw->SetAttribute("PronoiaKmin", UintegerValue(rate2kmin[nic_rate] * 1000));
        rdmaHw->SetAttribute("PronoiaKmax", UintegerValue(rate2kmax[nic_rate] * 1000));
        rdmaHw->SetAttribute("PronoiaPmax", DoubleValue(rate2pmax[nic_rate]));
        rdmaHw->SetAttribute("PronoiaFair", UintegerValue(pronoia_fair));
        rdmaHw->SetAttribute("PronoiaWire", UintegerValue(pronoia_wire));
      }

// ==== 8b. Frontend: the PRONOIA_* keys (stage 3-4: fair-convergence candidates, input fixes, trace; 0 = as first deployed)
// astra-sim-alibabacloud/astra-sim/network_frontend/ns3/common.h, lines 870-886 after the patch
  if (pronoia_wire > 1 || (pronoia_wire && cc_mode != 12)) {
    std::cerr << "PRONOIA_WIRE must be 0 or 1 and needs CC_MODE 12" << std::endl;
    exit(-1);
  }
  if (cc_mode == 12 && global_t == 1)  // Pronoia's queueing delay is RTT minus the host pair's base RTT (FIX-032)
    std::cerr << "warning: CC_MODE 12 (Pronoia) with GLOBAL_T 1: every QP's base RTT is the network's largest (maxRtt), "
                 "so flows on shorter paths underestimate their queueing delay; pronoia.conf sets GLOBAL_T 0" << std::endl;
  if (pronoia_trace > 1 || (pronoia_trace && cc_mode != 12)) {
    std::cerr << "PRONOIA_TRACE must be 0 or 1 and needs CC_MODE 12" << std::endl;
    exit(-1);
  }
  if (pronoia_trace) {
    RdmaHw::s_pnTrace = fopen("pronoia_trace.txt", "w");
    fprintf(RdmaHw::s_pnTrace, "now node dip sport n n_ecn x1 y1 x2 y2 b0 cap d r rho_raw rho T u inc R_old R p ai\n");
  }
  if (pronoia_fair)
    std::cout << "Pronoia fair-convergence candidate " << (pronoia_fair == 1 ? "(b) smoothed r, rho" : pronoia_fair == 2 ? "(c) a C on every update" : pronoia_fair == 3 ? "(d) slope within one packet taken as 0" : pronoia_fair == 4 ? "(e) batches of packets sent after the last update" : pronoia_fair == 5 ? "(e)+(c)" : pronoia_fair == 6 ? "(e) + one packet per loop" : pronoia_fair == 7 ? "(e) + share point in the band" : pronoia_fair == 8 ? "share point in the band" : pronoia_fair == 9 ? "(e) + share point, no a C" : pronoia_fair == 10 ? "share point, no a C" : pronoia_fair == 11 ? "(e) + share point for every queue below it, no a C" : "(e) + share point as the target below D, both ways, no a C") << std::endl;

// ==== 9. Frontend: the prior B of each injected flow
// astra-sim-alibabacloud/astra-sim/network_frontend/ns3/entry.h, lines 242-270 after the patch
  // Pronoia prior for injected flows: B = bytes of the flows into the same receiver released together, i.e. in the same
  // coflow when COFLOW_FILE is given (an All-to-All step, a KV transfer), otherwise with the same start time (flows
  // without dependencies); B = the flow's own size when unknown. Collective QPs get no entry (line-rate start).
  if (cc_mode == 12) {
    std::vector<int64_t> group(injected_flows.size(), -1);
    if (!coflow_file.empty()) {
      std::ifstream cf(coflow_file);
      uint64_t idx, co;
      while (cf >> idx >> co)
        if (idx < group.size())
          group[idx] = (int64_t)co;
    }
    std::map<std::pair<uint32_t, int64_t>, uint64_t> wave;  // (receiver, wave) -> bytes
    auto key = [&](uint32_t i) -> std::pair<uint32_t, int64_t> {
      const InjectedFlow &f = injected_flows[i];
      if (group[i] >= 0) return {f.dst, group[i]};
      if (f.deps.empty()) return {f.dst, -1 - llround(f.start_s * 1e9)};
      return {f.dst, INT64_MIN};  // unknown
    };
    for (uint32_t i = 0; i < injected_flows.size(); i++)
      if (!is_barrier(injected_flows[i]))
        wave[key(i)] += injected_flows[i].size;
    for (uint32_t i = 0; i < injected_flows.size(); i++) {
      const InjectedFlow &f = injected_flows[i];
      if (is_barrier(f))
        continue;
      auto k = key(i);
      RdmaHw::s_pnPrior[std::make_tuple(serverAddress[f.src].Get(), serverAddress[f.dst].Get(), injected_ports[i])] =
          k.second == INT64_MIN ? f.size : wave[k];
