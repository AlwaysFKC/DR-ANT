<!-- DR-ANT proposal text. Edit here, then run: .venv\Scripts\python.exe proposal\build.py -->
<!-- Markup: **bold**  *italic*  ~subscript~  ^superscript^  {key} = value from team.json -->

# DR-ANT: A Dual-Role Reconfigurable Parasitic Antenna for Ambient Wi-Fi Communication and Passive Detection of RF-Silent Drones

@byline Team {team} – {student1} and {student2} (undergraduate students), {university}, {country}. Mentor: {mentor}, IEEE AP-S member {aps_number}.

## 1. Concept and application

Drones guided through an optical fiber carry no radio link, so the RF detectors used against drones cannot
see them [1]. Their spinning blades still scatter, and periodically modulate, the Wi-Fi signals present in
almost every building. DR-ANT (dual-role antenna) is a single-port, receive-only reconfigurable antenna that
uses those ambient signals for two goals that physics puts in conflict. In *communication mode* it steers its
beam to a chosen COTS router and a null to a strong interferer. In *sensing mode* it does the opposite: it
nulls the router, which is the illuminator, and points the beam at the watched sector. This frees the 8-bit
dynamic range of a low-cost receiver for weak echoes and reshapes the static channel vector that sets the
sensitivity of Wi-Fi sensing [2], [3]. A supervisor moves the antenna along the measured
communication–sensing trade-off in real time, or interleaves both states packet by packet.
Pattern-reconfigurable antennas have been used for Wi-Fi motion sensing at access points [4]; DR-ANT adds the
illuminator null, the explicit ISAC trade-off and rotor detection, with one ESP32-S3 used strictly as a
passive sniffer and unmodified routers, a phone hotspot and BLE beacons as the only transmitters.

## 2. Antenna system to be built

DR-ANT is a seven-element electronically steerable parasitic array radiator (ESPAR) [5], [6]: one fed
monopole surrounded by six parasitic monopoles on a 0.25λ ring. A parasitic element is not connected to the
receiver; its current is induced by mutual coupling and set by its load reactance *jx*~k~, so the equivalent
array weights are **w** = 2*z*~s~(**Y**^−1^ + **X**)^−1^**u**~0~, with **Y** the 7-port admittance
matrix and **X** = diag(*z*~s~, *jx*~1~, …, *jx*~6~) [6]. Instead of varactors, which need up to 20 V of
bias in [5], each parasitic is terminated by a GPIO-controlled SP4T antenna-aperture tuning switch (Infineon
BGSA143GL10, R~ON~ = 1.15 Ω, C~OFF~ = 140 fF) that selects one of four loads: via short, 4.7 nH, 1.0 pF,
or all-off. The all-off state is not an open circuit: the four C~OFF~ in parallel give about −j105 Ω,
and our model includes it. This gives 4^6^ = 4096 antenna states.

![Fig. 1. (a) DR-ANT geometry. (b) Six of the twelve beams and the all-off state, horizon cut. (c) Beam at 0° with a null at 120° on Wi-Fi channels 1, 7 and 13 (NEC-2 model).](figs/fig1.png)

Dimensions (Fig. 1a): 28.8 mm monopoles (0.235λ at 2.442 GHz) of 2 mm brass rod, a 30.7 mm ring radius,
and a Ø122.8 mm ground disk on 1.6 mm FR4 with a 30.7 mm ground skirt. A finite disk tilts the beam
upward (measured 46–56° from zenith in [7]; 35° in our model for a 0.75λ disk without a skirt);
the skirt [8] moves the peak to 85°, so routers on the same table fall inside the beam. We simulated the
antenna with the method of moments (NEC-2, wire-grid ground) and with a full-wave FDTD model (openEMS, FR4 board
and skirt included, 1.2 million cells), and solved the 7-port network for every state in both. Over Wi-Fi channels
1–13, 789 states (504 in the full-wave model) keep return loss above 6 dB, beams can be formed every 30° with
5.3–5.7 dBi realized gain (4.1–5.2 full-wave), 85° half-power beamwidth and 14 dB front-to-back ratio, and the
beam-to-null contrast (worst channel) has a median of 18 dB (16 full-wave) for 90–150° separations and 14 dB
(13) at 60° (Fig. 1b, c). Refining the cells from 2 to 1.5 mm changes the input impedance by 3%. With two-state (short/open)
switches the contrast falls to 13 dB, which is why we use four states. A codebook stores the best state for
each (beam, null) pair on a 30° grid and is recalibrated from measurements. Published prototypes reached
about 19 dB nulls with varactors [5] and about 8 dBi with SPDT switches [7]; our post-fabrication targets are
nulls of at least 10 dB and at least 4 dBi of gain.

## 3. Receiver and signal processing

**Receive-only by construction.** The ESP32-S3 runs in WIFI_MODE_NULL with promiscuous capture and channel
state information (CSI); BLE uses passive scanning. Unlike common CSI tools, it never sends pings, ESP-NOW
frames or probe requests: traffic is created by other COTS devices (a laptop streaming through the router),
and a second sniffer verifies that the receiver MAC address never appears on air. Every frame is tagged with
source MAC, sequence number, RSSI, AGC gain, time stamp, CSI of 52 subcarriers and the antenna state, which is
switched only between frames.

**Communication mode.** (i) Sweep the 12 beams and estimate the direction of arrival of each MAC by
power-pattern cross-correlation [6], [7]; (ii) load the codebook state “beam to A, null to B”; (iii) refine
online by coordinate ascent over the six 4-state loads with the cost *J* = RSSI~A~ − RSSI~B~. Because the
hardware cannot transmit, the data link is one-way: its quality is the frame-loss rate of TX A from gaps in its
802.11 sequence numbers, which are sent in the clear even with WPA2, plus the decoded payload of a BLE beacon.
The interferer uses a partially overlapping channel so that losses are SINR-limited and not hidden by CSMA. In
simulation on the full-wave patterns, this loop (codebook plus coordinate ascent, 32 evaluations of 0.1 s) raises the
SIR over the all-off state by a median of 16–18 dB within 3.2 s, and 97% of 60 random placements of the two
transmitters exceed 10 dB.

**Sensing mode.** The CSI amplitude is |*H*~s~ + *H*~d~| (static and dynamic paths) [3]. With 8-bit CSI and an
AGC that follows the total power, the echo-to-direct ratio |*H*~d~|/|*H*~s~| sets the sensitivity, which is
the direct-signal problem that passive radar solves with antenna nulls [2]. The sensing state minimizes
*H*~s~ from the illuminator while keeping gain toward the sector. Because it reshapes *H*~s~ physically,
before the random phase of each packet, it works where software “virtual multipath” cannot (single antenna,
random phase) [3]. Outputs are an angular activity map (motion-band energy per beam, 6 beams × 200 ms) and a
rotor detector: a Lomb–Scargle periodogram (packets arrive irregularly) of the first principal component of
the subcarrier amplitudes, followed by a harmonic-comb search, since two-blade rotors produce lines at
2*f*~rot~ and its multiples [9].

**ISAC supervisor.** Fig. 2b shows the conflict in our scene model (Fig. 2a; 20 dBm routers, walls with
|Γ| = 0.5): the best communication state gives an SIR of +17.2 dB (all-off: −0.9 dB) and no sensing gain,
while the best sensing state raises echo-to-direct by 21.6 dB but nulls the router. The supervisor (a)
selects a point on this Pareto front with a “more communication ↔ more sensing” control or (b) interleaves
both states packet by packet, and it switches mode automatically (falling *J* → communication; detected
activity → sensing on that sector). For a 10-inch blade of −30 dBsm at 2400 rpm and 500 packets/s, the comb
statistic rises from about 13 dB (all-off) to about 22 dB (sensing state); at −40 dBsm, typical of plastic
blades, only the sensing state detects the 80 Hz comb (about 18 dB versus 6 dB; 5.6–7.4 dB with no target).
These are model results; their assumptions (AGC behavior, blade RCS) are the first things we will measure.

![Fig. 2. (a) Demonstration scene, top view. (b) Communication–sensing trade-off over all states matched at 2.442 GHz. (c) Rotor periodogram for the all-off and sensing states; dotted lines mark multiples of 80 Hz.](figs/fig2.png)

## 4. Demonstration setup and quantities measured

A 2 m × 1.5 m table holds DR-ANT on a 30 cm mast, router A (desired link and illuminator), a phone hotspot
or router B (interferer), a BLE beacon, a guarded rotor bench (brushless motor, 10-inch carbon and plastic
propellers, mains supply, no battery) placed off the line between A and the receiver, and a walking person.
A laptop dashboard shows in real time the mode and antenna state, the calibrated polar pattern, SIR and frame
loss, the activity map, the spectrogram with the detected comb, and the operating point on the Pareto front.
Table I lists what we will measure.

Table: TABLE I. Experiments and targets | 0.45, 3.6, 3.0
| ID | Measurement | Quantity / target |
| E1 | S~11~ of each state with a 6 GHz VNA | Return loss > 6 dB on channels 1–13 |
| E2 | Patterns on a stepper turntable, RSSI of a fixed beacon | 12 beams; nulls ≥ 10 dB |
| E3 | Simulation versus measurement | Beam and null angle error ≤ 15° |
| E4 | Communication with an interferer, 10 placements | Median SIR gain ≥ 10 dB; frame loss |
| E5 | Sensing state versus all-off | Echo-to-direct and motion SNR gain ≥ 5 dB |
| E6 | Rotor (carbon, plastic; 1–3 m) versus person, fan, empty room | ROC; P~d~ ≥ 0.9 at P~fa~ ≤ 0.1 within 2 m |
| E7 | Closed-loop recovery after moving a transmitter | Convergence < 5 s |
| E8 | Measured Pareto front and packet interleaving | Trade-off shown and swept live |
| E9 | Reproduction by a student outside the team | Completed in one class session |

## 5. Educational material

Three 15-minute experiments, each with one page of theory for non-engineers: “Find the router” (beam steering
and the Yagi idea of directors and reflectors), “Hide from the router” (nulls and interference) and “See
without a camera” (echoes, why nulling the transmitter helps, the rotor comb). We will publish KiCad files
ready for low-cost PCB-assembly services, the firmware, the dashboard, the NEC scripts and the codebook, so
that a class can build the antenna without RF instruments; the VNA is used only for verification.

## 6. Plan and risks

Before January 21, with our own funds, we will measure the passive CSI rate, the AGC behavior and the rotor
visibility. If the rate stays below 250 frames/s, we lower the rotor speed (40 Hz lines) and make the person
and a fan the main targets, which keeps every antenna objective. If fabricated nulls are shallow, the
measured codebook and the closed loop compensate, and a second PCB is budgeted. On site we will use only
transmitters certified in Japan (routers bought there or phone hotspots). Software is free (NEC-2, openEMS,
KiCad, ESP-IDF, Python).

<!-- The BOM table must keep 'Total' as its last row: build.py checks the sum and the US$1,500 limit. -->
Table: TABLE II. Bill of materials (estimated prices) | 6.0, 1.0
| Item | USD |
| ESP32-S3-DevKitC-1U boards with u.FL connector (×3) | 51 |
| SP4T switches (×24), 0402 inductors and capacitors, GPIO expanders | 60 |
| Antenna PCB with assembly service, two iterations, shipping | 300 |
| Brass rods, skirt strip, SMA connectors and u.FL pigtails | 50 |
| VNA up to 6.3 GHz, calibration kit, cables, attenuators | 280 |
| Turntable: stepper motor, driver, 3D-printed parts | 40 |
| COTS sources: 2 routers, 2 more bought in Japan, 3 BLE beacons | 165 |
| Rotor bench: motor, ESC, servo tester, carbon and plastic propellers, guard, 12 V supply | 110 |
| Mast, tripods, desk fan; transport cases | 120 |
| Classroom kit spares and printed guides | 40 |
| Contingency (about 12%) | 150 |
| Total | 1366 |

## References

[1] Unmanned Systems Technology, “The growing challenge of fiber-optic drones in modern C-UAS operations,” 2026.
[2] M. Villano, F. Colone, P. Lombardo, “Antenna array for passive radar: configuration design and adaptive approaches to disturbance cancellation,” *Int. J. Antennas Propag.*, art. 920639, 2013.
[3] K. Niu et al., “Boosting fine-grained activity sensing by embracing wireless multipath effects,” *Proc. ACM CoNEXT*, 2018.
[4] M. Santoboni et al., “Wireless LAN sensing with smart antennas,” *Proc. EuCAP*, 2022.
[5] C. Sun, A. Hirata, T. Ohira, N. C. Karmakar, “Fast beamforming of electronically steerable parasitic array radiator antennas: theory and experiment,” *IEEE Trans. Antennas Propag.*, vol. 52, no. 7, 2004.
[6] M. Taromaru, T. Ohira, “Electronically steerable parasitic array radiator antenna: principle, control theory and its applications,” *URSI General Assembly*, 2005.
[7] M. Rzymowski, K. Nyka, L. Kulas, “Direction of arrival estimation based on received signal strength using two-row ESPAR antenna,” *Sensors*, vol. 22, art. 2034, 2022.
[8] R. Schlub, J. Lu, T. Ohira, “Seven-element ground skirt monopole ESPAR antenna design from a genetic algorithm and the finite element method,” *IEEE Trans. Antennas Propag.*, vol. 51, no. 11, 2003.
[9] H. C. Alves Costa et al., “Modelling micro-Doppler signature of drone propellers in distributed ISAC,” arXiv:2401.14287, 2024.
