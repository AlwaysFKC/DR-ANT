"""Build the 4-page proposal (Times New Roman 12 pt) as DOCX, then PDF through MS Word.

Usage: python proposal/build_proposal.py
Placeholders in [brackets] must be filled in by the team before submission.
"""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt

HERE = Path(__file__).resolve().parent
FIGS = HERE / 'figs'
DOCX = HERE / 'DR-ANT_proposal.docx'
PDF = HERE / 'DR-ANT_proposal.pdf'
FONT = 'Times New Roman'

doc = Document()
sec = doc.sections[0]
sec.page_width, sec.page_height = Inches(8.5), Inches(11)
for side in ('left_margin', 'right_margin'):
    setattr(sec, side, Inches(0.7))
sec.top_margin = Inches(0.6)
sec.bottom_margin = Inches(0.6)

st = doc.styles['Normal']
st.font.name = FONT
st.font.size = Pt(12)
st.element.rPr.rFonts.set(qn('w:eastAsia'), FONT)
pf = st.paragraph_format
pf.space_before = Pt(0)
pf.space_after = Pt(0)
pf.line_spacing = 1.0


def para(text='', bold_lead=None, align=WD_ALIGN_PARAGRAPH.JUSTIFY, space_after=2, italic=False):
    p = doc.add_paragraph()
    p.alignment = align
    p.paragraph_format.space_after = Pt(space_after)
    if bold_lead:
        r = p.add_run(bold_lead)
        r.bold = True
    _runs(p, text, italic)
    return p


def _runs(p, text, italic=False):
    """Very small markup: **x** = bold, ~x~ = subscript x, ^x^ = superscript x, *x* = italic x."""
    import re
    for tok in re.split(r'(\*\*[^*]+\*\*|~[^~]+~|\^[^^]+\^|\*[^*]+\*)', text):
        if not tok:
            continue
        if tok.startswith('**') and tok.endswith('**') and len(tok) > 4:
            r = p.add_run(tok[2:-2])
            r.bold = True
        elif tok.startswith('~') and tok.endswith('~') and len(tok) > 2:
            r = p.add_run(tok[1:-1])
            r.font.subscript = True
        elif tok.startswith('^') and tok.endswith('^') and len(tok) > 2:
            r = p.add_run(tok[1:-1])
            r.font.superscript = True
        elif tok.startswith('*') and tok.endswith('*') and len(tok) > 2:
            r = p.add_run(tok[1:-1])
            r.italic = True
        else:
            r = p.add_run(tok)
            r.italic = italic


def heading(text):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(3)
    p.paragraph_format.space_after = Pt(1)
    p.paragraph_format.keep_with_next = True
    r = p.add_run(text)
    r.bold = True


def figure(path, caption, width=7.05):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.keep_with_next = True
    p.add_run().add_picture(str(path), width=Inches(width))
    c = para(caption, align=WD_ALIGN_PARAGRAPH.JUSTIFY, space_after=3)
    return c


def set_cell_margins(table, top=0, bottom=0, left=50, right=50):
    tbl_pr = table._tbl.tblPr
    mar = OxmlElement('w:tblCellMar')
    for k, v in (('top', top), ('bottom', bottom), ('left', left), ('right', right)):
        e = OxmlElement(f'w:{k}')
        e.set(qn('w:w'), str(v))
        e.set(qn('w:type'), 'dxa')
        mar.append(e)
    tbl_pr.append(mar)


def table(rows, widths, header=True, caption=None):
    if caption:
        c = para(caption, align=WD_ALIGN_PARAGRAPH.CENTER, space_after=1)
        c.paragraph_format.keep_with_next = True
    t = doc.add_table(rows=len(rows), cols=len(rows[0]))
    t.style = 'Table Grid'
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    set_cell_margins(t)
    for i, row in enumerate(rows):
        for j, val in enumerate(row):
            cell = t.cell(i, j)
            cell.width = Inches(widths[j])
            p = cell.paragraphs[0]
            p.paragraph_format.space_after = Pt(0)
            if header and i == 0:
                r = p.add_run(val)
                r.bold = True
            else:
                _runs(p, val)
    doc.add_paragraph().paragraph_format.space_after = Pt(0)
    return t


# --------------------------------------------------------------------- content
t = doc.add_paragraph()
t.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = t.add_run('DR-ANT: A Dual-Role Reconfigurable Parasitic Antenna for Ambient Wi-Fi '
              'Communication and Passive Detection of RF-Silent Drones')
r.bold = True
para('Team DR-ANT \u2013 [Student 1] and [Student 2] (undergraduate students), [University, Country]. '
     'Mentor: [Name], IEEE AP-S member [number].', align=WD_ALIGN_PARAGRAPH.CENTER, space_after=4)

heading('1. Concept and application')
para('Drones guided through an optical fiber carry no radio link, so the RF detectors used against drones cannot '
     'see them [1]. Their spinning blades still scatter, and periodically modulate, the Wi-Fi signals present in '
     'almost every building. DR-ANT (dual-role antenna) is a single-port, receive-only reconfigurable antenna that '
     'uses those ambient signals for two goals that physics puts in conflict. In *communication mode* it steers its '
     'beam to a chosen COTS router and a null to a strong interferer. In *sensing mode* it does the opposite: it '
     'nulls the router, which is the illuminator, and points the beam at the watched sector. This frees the 8-bit '
     'dynamic range of a low-cost receiver for weak echoes and reshapes the static channel vector that sets the '
     'sensitivity of Wi-Fi sensing [2], [3]. A supervisor moves the antenna along the measured '
     'communication\u2013sensing trade-off in real time, or interleaves both states packet by packet. '
     'Pattern-reconfigurable antennas have been used for Wi-Fi motion sensing at access points [4]; DR-ANT adds the '
     'illuminator null, the explicit ISAC trade-off and rotor detection, with one ESP32-S3 used strictly as a '
     'passive sniffer and unmodified routers, a phone hotspot and BLE beacons as the only transmitters.')

heading('2. Antenna system to be built')
para('DR-ANT is a seven-element electronically steerable parasitic array radiator (ESPAR) [5], [6]: one fed '
     'monopole surrounded by six parasitic monopoles on a 0.25\u03bb ring. A parasitic element is not connected to the '
     'receiver; its current is induced by mutual coupling and set by its load reactance *jx*~k~, so the equivalent '
     'array weights are **w** = 2*z*~s~(**Y**^\u22121^ + **X**)^\u22121^**u**~0~, with **Y** the 7-port admittance '
     'matrix and **X** = diag(*z*~s~, *jx*~1~, \u2026, *jx*~6~) [6]. Instead of varactors, which need up to 20 V of '
     'bias in [5], each parasitic is terminated by a GPIO-controlled SP4T antenna-aperture tuning switch (Infineon '
     'BGSA143GL10, R~ON~ = 1.15 \u03a9, C~OFF~ = 140 fF) that selects one of four loads: via short, 4.7 nH, 1.0 pF, '
     'or all-off. The all-off state is not an open circuit: the four C~OFF~ in parallel give about \u2212j105 \u03a9, '
     'and our model includes it. This gives 4^6^ = 4096 antenna states.')
figure(FIGS / 'fig1.png', 'Fig. 1. (a) DR-ANT geometry. (b) Six of the twelve beams and the all-off state, horizon '
       'cut. (c) Beam at 0\u00b0 with a null at 120\u00b0 on Wi-Fi channels 1, 7 and 13 (NEC-2 model).')
para('Dimensions (Fig. 1a): 28.8 mm monopoles (0.235\u03bb at 2.442 GHz) of 2 mm brass rod, a 30.7 mm ring radius, '
     'and a \u00d8122.8 mm ground disk on 1.6 mm FR4 with a 30.7 mm ground skirt. A finite disk tilts the beam '
     'upward (measured 46\u201356\u00b0 from zenith in [7]; 35\u00b0 in our model for a 0.75\u03bb disk without a skirt); '
     'the skirt [8] moves the peak to 85\u00b0, so routers on the same table fall inside the beam. We simulated the '
     'antenna with the method of moments (NEC-2, wire-grid ground) and solved the 7-port network for every state; '
     'a full-wave openEMS model with FR4 and connector follows after selection. Over Wi-Fi channels 1\u201313, 789 '
     'states keep return loss above 6 dB, beams can be formed every 30\u00b0 with 5.3\u20135.7 dBi realized gain, '
     '85\u00b0 half-power beamwidth and 14 dB front-to-back ratio, and the beam-to-null contrast (worst channel) has a '
     'median of 18 dB for 90\u2013150\u00b0 separations and 14 dB at 60\u00b0 (Fig. 1b, c). With two-state (short/open) '
     'switches the contrast falls to 13 dB, which is why we use four states. A codebook stores the best state for '
     'each (beam, null) pair on a 30\u00b0 grid and is recalibrated from measurements. Published prototypes reached '
     'about 19 dB nulls with varactors [5] and about 8 dBi with SPDT switches [7]; our post-fabrication targets are nulls of '
     'at least 10 dB and at least 4 dBi of gain.')

heading('3. Receiver and signal processing')
para('The ESP32-S3 runs in WIFI_MODE_NULL with promiscuous capture and channel state information (CSI); BLE uses '
     'passive scanning. Unlike common CSI tools, it never sends pings, ESP-NOW frames or probe requests: traffic is '
     'created by other COTS devices (a laptop streaming through the router), and a second sniffer verifies that '
     'the receiver MAC address never appears on air. Every frame is tagged with source MAC, sequence number, RSSI, '
     'AGC gain, time stamp, CSI of 52 subcarriers and the antenna state, which is switched only between frames.',
     bold_lead='Receive-only by construction. ')
para('(i) Sweep the 12 beams and estimate the direction of arrival of each MAC by power-pattern '
     'cross-correlation [6], [7]; (ii) load the codebook state \u201cbeam to A, null to B\u201d; (iii) refine online by '
     'coordinate ascent over the six 4-state loads with the cost *J* = RSSI~A~ \u2212 RSSI~B~. Because the hardware '
     'cannot transmit, the data link is one-way: its quality is the frame-loss rate of TX A from gaps in its 802.11 '
     'sequence numbers, which are sent in the clear even with WPA2, plus the decoded payload of a BLE beacon. The '
     'interferer uses a partially overlapping channel so that losses are SINR-limited and not hidden by CSMA.',
     bold_lead='Communication mode. ')
para('The CSI amplitude is |*H*~s~ + *H*~d~| (static and dynamic paths) [3]. With 8-bit CSI and an AGC that '
     'follows the total power, the echo-to-direct ratio |*H*~d~|/|*H*~s~| sets the sensitivity, which is the '
     'direct-signal problem that passive radar solves with antenna nulls [2]. The sensing state minimizes *H*~s~ from '
     'the illuminator while keeping gain toward the sector. Because it reshapes *H*~s~ physically, before the random '
     'phase of each packet, it works where software \u201cvirtual multipath\u201d cannot (single antenna, random phase) '
     '[3]. Outputs are an angular activity map (motion-band energy per beam, 6 beams \u00d7 200 ms) and a rotor '
     'detector: a Lomb\u2013Scargle periodogram (packets arrive irregularly) of the first principal component of the '
     'subcarrier amplitudes, followed by a harmonic-comb search, since two-blade rotors produce lines at 2*f*~rot~ '
     'and its multiples [9].', bold_lead='Sensing mode. ')
para('Fig. 2b shows the conflict in our scene model (Fig. 2a; 20 dBm routers, walls with |\u0393| = 0.5): the best '
     'communication state gives an SIR of +17.2 dB (all-off: \u22120.9 dB) and no sensing gain, while the best sensing '
     'state raises echo-to-direct by 21.6 dB but nulls the router. The supervisor (a) selects a point on this Pareto '
     'front with a \u201cmore communication \u2194 more sensing\u201d control or (b) interleaves both states packet by '
     'packet, and it switches mode automatically (falling *J* \u2192 communication; detected activity \u2192 sensing on '
     'that sector). For a 10-inch blade of \u221230 dBsm at 2400 rpm and 500 packets/s, the comb statistic rises from '
     'about 13 dB (all-off) to about 22 dB (sensing state); at \u221240 dBsm, typical of plastic blades, only the '
     'sensing state detects the 80 Hz comb (about 18 dB versus 6 dB; 5.6\u20137.4 dB with no target). These are model results; their '
     'assumptions (AGC behavior, blade RCS) are the first things we will measure.', bold_lead='ISAC supervisor. ')
figure(FIGS / 'fig2.png', 'Fig. 2. (a) Demonstration scene, top view. (b) Communication\u2013sensing trade-off over all '
       'states matched at 2.442 GHz. (c) Rotor periodogram for the all-off and sensing states; dotted lines mark multiples of '
       '80 Hz.')

heading('4. Demonstration setup and quantities measured')
para('A 2 m \u00d7 1.5 m table holds DR-ANT on a 30 cm mast, router A (desired link and illuminator), a phone hotspot '
     'or router B (interferer), a BLE beacon, a guarded rotor bench (brushless motor, 10-inch carbon and plastic '
     'propellers, mains supply, no battery) placed off the line between A and the receiver, and a walking person. A '
     'laptop dashboard shows in real time the mode and antenna state, the calibrated polar pattern, SIR and frame '
     'loss, the activity map, the spectrogram with the detected comb, and the operating point on the Pareto front. '
     'Table I lists what we will measure.')
table([
    ['ID', 'Measurement', 'Quantity / target'],
    ['E1', 'S~11~ of each state with a 6 GHz VNA', 'Return loss > 6 dB on channels 1\u201313'],
    ['E2', 'Patterns on a stepper turntable, RSSI of a fixed beacon', '12 beams; nulls \u2265 10 dB'],
    ['E3', 'Simulation versus measurement', 'Beam and null angle error \u2264 15\u00b0'],
    ['E4', 'Communication with an interferer, 10 placements', 'Median SIR gain \u2265 10 dB; frame loss'],
    ['E5', 'Sensing state versus all-off', 'Echo-to-direct and motion SNR gain \u2265 5 dB'],
    ['E6', 'Rotor (carbon, plastic; 1\u20133 m) versus person, fan, empty room', 'ROC; P~d~ \u2265 0.9 at P~fa~ \u2264 0.1 within 2 m'],
    ['E7', 'Closed-loop recovery after moving a transmitter', 'Convergence < 5 s'],
    ['E8', 'Measured Pareto front and packet interleaving', 'Trade-off shown and swept live'],
    ['E9', 'Reproduction by a student outside the team', 'Completed in one class session'],
], widths=[0.45, 3.6, 3.0], caption='TABLE I. Experiments and targets')

heading('5. Educational material')
para('Three 15-minute experiments, each with one page of theory for non-engineers: \u201cFind the router\u201d (beam '
     'steering and the Yagi idea of directors and reflectors), \u201cHide from the router\u201d (nulls and '
     'interference) and \u201cSee without a camera\u201d (echoes, why nulling the transmitter helps, the rotor comb). '
     'We will publish KiCad files ready for low-cost PCB-assembly services, the firmware, the dashboard, the NEC '
     'scripts and the codebook, so that a class can build the antenna without RF instruments; the VNA is used only '
     'for verification.')

heading('6. Plan and risks')
para('Before January 21, with our own funds, we will measure the passive CSI rate, the AGC behavior and the rotor '
     'visibility. If the rate stays below 250 frames/s, we lower the rotor speed (40 Hz lines) and make the person '
     'and a fan the main targets, which keeps every antenna objective. If fabricated nulls are shallow, the measured '
     'codebook and the closed loop compensate, and a second PCB is budgeted. On site we will use only transmitters '
     'certified in Japan (routers bought there or phone hotspots). Software is free (NEC-2, openEMS, KiCad, '
     'ESP-IDF, Python).')

table([
    ['Item', 'USD'],
    ['ESP32-S3-DevKitC-1U boards with u.FL connector (\u00d73)', '51'],
    ['SP4T switches (\u00d724), 0402 inductors and capacitors, GPIO expanders', '60'],
    ['Antenna PCB with assembly service, two iterations, shipping', '300'],
    ['Brass rods, skirt strip, SMA connectors and u.FL pigtails', '50'],
    ['VNA up to 6.3 GHz, calibration kit, cables, attenuators', '280'],
    ['Turntable: stepper motor, driver, 3D-printed parts', '40'],
    ['COTS sources: 2 routers, 2 more bought in Japan, 3 BLE beacons', '165'],
    ['Rotor bench: motor, ESC, servo tester, carbon and plastic propellers, guard, 12 V supply', '110'],
    ['Mast, tripods, desk fan; transport cases', '120'],
    ['Classroom kit spares and printed guides', '40'],
    ['Contingency (about 12%)', '150'],
    ['Total', '1366'],
], widths=[6.0, 1.0], caption='TABLE II. Bill of materials (estimated prices)')

heading('References')
refs = [
    '[1] Unmanned Systems Technology, \u201cThe growing challenge of fiber-optic drones in modern C-UAS operations,\u201d 2026.',
    '[2] M. Villano, F. Colone, P. Lombardo, \u201cAntenna array for passive radar: configuration design and adaptive '
    'approaches to disturbance cancellation,\u201d *Int. J. Antennas Propag.*, art. 920639, 2013.',
    '[3] K. Niu et al., \u201cBoosting fine-grained activity sensing by embracing wireless multipath effects,\u201d '
    '*Proc. ACM CoNEXT*, 2018.',
    '[4] M. Santoboni et al., \u201cWireless LAN sensing with smart antennas,\u201d *Proc. EuCAP*, 2022.',
    '[5] C. Sun, A. Hirata, T. Ohira, N. C. Karmakar, \u201cFast beamforming of electronically steerable parasitic '
    'array radiator antennas: theory and experiment,\u201d *IEEE Trans. Antennas Propag.*, vol. 52, no. 7, 2004.',
    '[6] M. Taromaru, T. Ohira, \u201cElectronically steerable parasitic array radiator antenna: principle, control '
    'theory and its applications,\u201d *URSI General Assembly*, 2005.',
    '[7] M. Rzymowski, K. Nyka, L. Kulas, \u201cDirection of arrival estimation based on received signal strength '
    'using two-row ESPAR antenna,\u201d *Sensors*, vol. 22, art. 2034, 2022.',
    '[8] R. Schlub, J. Lu, T. Ohira, \u201cSeven-element ground skirt monopole ESPAR antenna design from a genetic '
    'algorithm and the finite element method,\u201d *IEEE Trans. Antennas Propag.*, vol. 51, no. 11, 2003.',
    '[9] H. C. Alves Costa et al., \u201cModelling micro-Doppler signature of drone propellers in distributed ISAC,\u201d '
    'arXiv:2401.14287, 2024.',
]
for rtxt in refs:
    para(rtxt, align=WD_ALIGN_PARAGRAPH.LEFT, space_after=0)

doc.save(DOCX)
print('wrote', DOCX)

# --------------------------------------------------------------------- PDF via Word
ps = (f"$w = New-Object -ComObject Word.Application; $w.Visible = $false; "
      f"$d = $w.Documents.Open('{DOCX}'); $d.SaveAs([ref]'{PDF}', [ref]17); "
      f"$n = $d.ComputeStatistics(2); $d.Close([ref]0); $w.Quit(); Write-Output \"pages=$n\"")
res = subprocess.run(['powershell', '-NoProfile', '-Command', ps], capture_output=True, text=True, timeout=180)
print(res.stdout.strip(), res.stderr.strip()[:400])
