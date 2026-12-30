# How DR-ANT works, for non-engineers

> **Notice (30 Dec 2026):** written for the earlier 2.4-GHz version. The current design is `spec/design.md` v1.0 (5.5 GHz, 12.8 mm rods, SDR receiver). To be updated before the final submission.

*Draft for the final report and the classroom guide. Written before the first prototype, so every statement about what the system "does" is what the physics and our simulations predict. It becomes a result only after the measurements in `docs/medidas/`.*

## 1. An antenna that can "look" and "plug its ears"

A flashlight sends light mostly in one direction. A microphone with a cupped hand hears one direction better than the others. A Wi-Fi antenna is the same kind of device, but for radio waves: the shape and the objects around it decide from where it hears best.

DR-ANT has seven small metal rods standing on a metal plate. Only the **middle rod** is connected to the receiver. The six rods around it are not connected to anything the receiver can see. Each of them is joined to the plate through a tiny electronic switch that can choose one of four "connections":

| Switch position | What the rod does |
|---|---|
| straight to the plate | acts like a **mirror**: it pushes the signal back |
| through a small coil | acts like a **lens**: it lets the wave pass and bends it a little |
| through a tiny capacitor | acts like a lens of the opposite kind |
| not connected | the rod almost disappears |

The rods are close enough that a wave reaching one of them also moves the others, like ripples reaching several floating corks. By choosing the positions of the six switches, we choose which rods are mirrors and which are lenses. With the right choice, the middle rod hears **strongly from one direction** (the *beam*) and **very weakly from another** (the *null*). Six switches with four positions each give 4,096 combinations, and a computer can change them in a few millionths of a second.

This is the old idea of the Yagi TV antenna (rods that direct the signal), but electronic and without moving parts.

## 2. Two jobs that pull in opposite directions

DR-ANT listens to ordinary Wi-Fi routers and Bluetooth beacons. It never transmits. It has two jobs.

**Job 1, communication.** Two devices talk at the same time, a router we want to listen to and a phone hotspot that is just noise for us. We point the beam at the router and the null at the hotspot, like turning toward one speaker in a crowded room while covering the ear that faces the other.

**Job 2, sensing.** A Wi-Fi signal does not only go straight from the router to the antenna. It also bounces on walls, furniture and people. If someone moves, one of the bounces changes and the total signal wobbles slightly. By watching the wobble we can tell that something moves, and from which direction.

## 3. Why we "block the router" to see better

Imagine looking for a faint star right next to the Sun. You cannot see it, because the Sun is too bright. If you block the Sun with your hand, the star appears.

The router is our Sun: its direct signal is thousands of times stronger than the faint bounce from a hand or a propeller. The receiver measures everything on a fixed scale, so the strong direct signal uses up most of the scale and the faint wobble is lost in the rounding. Putting the antenna's null on the router **blocks the Sun**, and the wobble becomes visible.

So the two jobs ask for opposite things: for communication we want the router loud; for sensing we want it quiet. DR-ANT can sit anywhere between the two extremes, and it can also alternate quickly between them. In our simulations the best "communication" setting makes the wanted router 17 dB stronger than the interferer, and the best "sensing" setting makes the faint echo about 22 dB larger relative to the direct signal. (These are model results.)

## 4. How a propeller gives itself away

A spinning propeller reflects the signal in short flashes, once every time a blade passes, like a strobe light. The flashes come at a steady rate, so the received signal is not random: it has a regular rhythm, as if it were a musical note with overtones.

For a two-blade propeller turning 40 times per second (2,400 rpm), the note is 80 Hz, and the overtones are at 160, 240 and 320 Hz. Looking at the signal as a "spectrum", those lines are evenly spaced like the teeth of a comb. A person walking or a desk fan does not produce that comb. The software looks for the comb, and when it finds one it knows a rotor is nearby.

This matters because drones guided through an optical fibre send **no radio signal at all**. Detectors that listen for a radio link cannot see them. But they still have to spin their propellers.

## 5. What is simulated and what is measured

*(Update this table with the real results before the final report.)*

| Statement | Status |
|---|---|
| The rod array can point a beam and place a null | simulated (two solvers); measured: pending |
| A null on the router improves sensing | simulated; measured: pending |
| The comb of a propeller can be seen with a low-cost Wi-Fi chip | simulated; measured: pending (first test: January) |

## Questions to check that a reader understood

Use them with two people who are not engineers, and fix the text wherever they hesitate.

1. Why do the six outer rods not need a cable to the receiver?
2. What does it mean to put a "null" on a device?
3. Why can a very strong signal hide a very weak one?
4. Why would a spinning propeller produce a regular pattern while a person walking does not?
5. Why is it a good thing that DR-ANT never transmits?

## Three 15-minute classroom activities

*The numbers in "what you should see" are expectations; confirm and correct them when the first prototype exists.*

### B1, Find the router
**Setup:** one router, DR-ANT on a table, the dashboard open.
**Do:** select the six beam states in turn (buttons 0°, 60°, … 300°) and watch the signal strength of the router.
**You should see:** one beam gives a clearly higher number; the router is in that direction. The direction estimate on the screen matches where you point.
**Talking point:** the six rods acting as mirrors and lenses.

### B2, Hide from the router
**Setup:** two transmitters (a router and a phone hotspot) in different directions.
**Do:** point the beam at the router and watch the "router minus hotspot" bar. Press *Auto*: the antenna searches for a better combination by itself.
**You should see:** the bar rises by several decibels within a few seconds; moving the hotspot makes it fall and recover.
**Talking point:** interference, and how a null is placed.

### B3, See without a camera
**Setup:** the router behind the antenna, a person who walks in front, a small fan on a stand (with a guard).
**Do:** switch to *Sensing*. Walk, then stop, then switch the fan on.
**You should see:** the activity map lights up in the direction of the person; with the fan on, the comb of lines appears in the spectrogram.
**Talking point:** the Sun and the star, and the strobe of the blades.
