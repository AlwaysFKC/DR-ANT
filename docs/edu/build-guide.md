# Build guide (DRAFT, for the ≤ 5-page PDF of the final submission)

> **Notice (30 Dec 2026):** written for the earlier 2.4-GHz version. The current design is `spec/design.md` v1.0 (5.5 GHz, 12.8 mm rods, SDR receiver). To be updated before the final submission.

> **Status: written before the first prototype.** Steps tagged **[verify]** must be checked on the real hardware and corrected. Costs and part numbers are the ones in `docs/bom.md`; confirm them at the time of the order. Do not submit this text as-is.

Goal: a class of students can build DR-ANT and repeat three experiments (`theory.md`, B1 to B3) with the parts below, a laptop, and no RF instruments. A vector network analyzer is only used to *verify* the antenna.

## 1. What you will build

A seven-rod antenna on a round metal plate, controlled by an ESP32-S3 board that only listens to Wi-Fi and Bluetooth, and a laptop program that shows the results. **The board never transmits.**

## 2. Parts

| Part | Quantity | Note |
|---|---|---|
| Antenna PCB, ordered with assembly from the files in `hardware/` | 1 (order 3) | 6 switches, 3 shift registers and a connector are placed by the manufacturer |
| Brass rods, Ø2 mm | 7 | cut to 28.8 mm with the printed template |
| Brass or copper strip | 1 | the "skirt", 30.7 mm wide, rolled into a ring and soldered **[verify: diameter and joint]** |
| ESP32-S3-DevKitC-1U (antenna connector) | 1 | |
| Short coaxial cable, u.FL to SMA | 1 | |
| USB cable (2.0, long) | 1 | USB 3.0 ports raise the radio noise: keep the board away from them |
| 3D-printed mast and rod template | 1 each | files in `hardware/printed/` **[to create]** |
| A Wi-Fi router, a phone with hotspot, a small desk fan with a guard | | for the activities |

## 3. Order the PCB

1. Open `hardware/dr-ant-espar/` **[to create]** and export the manufacturing files with `hardware/export.ps1`.
2. Upload the Gerber, BOM and placement files to a PCB assembly service. **[verify: that the chosen RF switch (BGSA143GL10) is in stock or can be supplied]**.
3. Choose 1.6 mm FR4, 2 layers, lead-free finish.

## 4. Assemble

1. Print the rod template (a plate with seven holes on the right circle). Place it on the board.
2. Push the seven rods through the template holes; solder each on the top face. They must stand straight and all at the same height. **[verify: tolerance achieved with the template]**
3. Roll the strip into a ring that fits the rim of the board, solder it along the edge so that it hangs below the board.
4. Connect the control header to the ESP32 board with six wires (power, ground, data, clock, latch) following the table printed on the board. **[verify: pin table]**
5. Connect the u.FL-SMA cable between the antenna board and the ESP32 board.
6. Mount the board on the mast, with the "0°" mark pointing at the front.

## 5. Quick electrical check

Without instruments: with the firmware running, the six LEDs (one per rod) should change when you press a state button in the program. With a VNA (optional): the return loss of the antenna in the "all-off" state should be better than 6 dB between 2.40 and 2.48 GHz **[verify: expected value after the first measurement]**.

## 6. Install the software

1. Install VS Code and the **ESP-IDF** extension (version 5.5), as in `docs/software.md`.
2. Open `firmware/csi-probe/`, choose the ESP32-S3, then *Build* and *Flash*.
3. Install Python 3.12 and run `pip install -r requirements.txt`.
4. Start the program with `python dashboard/app.py` (simulated data; the live receiver option is still to be written).

## 7. First run

1. Put the router a few metres from the antenna. Find its channel and MAC address in the router's status page.
2. Connect the laptop to the router by **cable**, and a phone to its Wi-Fi. Run `tools/traffic_gen.py` towards the phone's address so that the router transmits plenty of frames (`firmware/csi-probe/README.md`).
3. In the program, enter the channel and the router's MAC address.
4. You should see the signal strength change when you press the beam buttons.

## 8. The three activities

See `theory.md`. Each takes about 15 minutes.

## 9. If something does not work

| Symptom | Likely cause |
|---|---|
| No frames appear | wrong channel or MAC; the router is idle: start the traffic generator |
| The numbers jump | the board is next to a USB 3.0 port or the laptop: move it away |
| The beams look alike | a rod is not soldered or the template was not used **[verify]** |
| The program shows "bad frames" | the serial speed is too high for the cable: lower it in the firmware settings |

## 10. Safety

The fan or propeller in activity B3 must always have a guard. It runs from the mains supply or a bench supply: never from a battery pack. The antenna and the ESP32 board never transmit radio waves.
