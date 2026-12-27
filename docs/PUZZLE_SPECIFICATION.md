# THE FORGOTTEN - Physical Puzzle Setups Specification

All eight puzzles exist as physical environment set-dressing with readable clue objects and interaction props. **No puzzle logic, triggers, inventory or code was implemented** - this document is the art/setup spec for level and gameplay teams.

Shared conventions:
- Colour language follows the clue boards: blue, red, yellow, green with order pips 1-4 unless noted otherwise.
- Clue boards are 1.9 m tall, wall-adjacent boards with coloured tiles, pips and readable symbols; interaction props have matching colour buttons/levers/inserts.
- All previews are in `exports/upgraded/previews/puzzles/`.

## PZ01 - Colour-Coded Security Access

- **Concept:** Security checkpoint access panel
- **Clue type:** `clue_board_sequence`
- **Clue text:** Four colour tiles in order: blue, red, yellow, green. Paper pips count 1-4.
- **Interaction:** Four large colour buttons on the access panel, left to right: blue, red, yellow, green.
- **Solution:** Press blue, red, yellow, green.
- **Location:** A03 - Security Checkpoint (Puzzle setup)
  - Required objects: `access_panel`, `clue_board_sequence`
  - Validation: ALL PRESENT - counts: {'access_panel': 1, 'clue_board_sequence': 1}
  - Preview: `exports/upgraded/previews/puzzles/PZ01_Colour_Coded_Security_Access.png`

## PZ02 - Missing Fuse / Reception Bus

- **Concept:** Reception fuse and electrical panel
- **Clue type:** `fuse_panel + fuse_item`
- **Clue text:** Fuse panel has six sockets; two are visibly empty. One spare fuse lies on the floor.
- **Interaction:** Six fuse sockets on the panel and the loose fuse item on the floor in front.
- **Solution:** Fit the fuse into the empty socket that matches the unlit bus indicator.
- **Location:** A05 - Main Reception (Puzzle setup)
  - Required objects: `fuse_panel`, `fuse_item`, `clue_board_sequence`
  - Validation: ALL PRESENT - counts: {'fuse_panel': 1, 'fuse_item': 1, 'clue_board_sequence': 1}
  - Preview: `exports/upgraded/previews/puzzles/PZ02_Missing_Fuse___Reception_Bus.png`

## PZ03 - Toy Display Sequence

- **Concept:** Toy showroom display order
- **Clue type:** `clue_board_sequence`
- **Clue text:** Four numbered colour tiles: blue, red, yellow, green. The display repeats the same four colours out of order.
- **Interaction:** Four toy positions on the central display pedestal.
- **Solution:** Rearrange the toys to blue, red, yellow, green.
- **Location:** A07 - Toy Showroom (Puzzle setup)
  - Required objects: `toy_display`, `clue_board_sequence`
  - Validation: ALL PRESENT - counts: {'toy_display': 1, 'clue_board_sequence': 1}
  - Preview: `exports/upgraded/previews/puzzles/PZ03_Toy_Display_Sequence.png`

## PZ04 - Assembly Machine Sequence

- **Concept:** Assembly hall machine control order
- **Clue type:** `clue_board_sequence`
- **Clue text:** Numbered colour sequence board next to the control pedestal. Console has four matching buttons.
- **Interaction:** Four colour buttons and lever on the machine console.
- **Solution:** Start the line in order blue, red, yellow, green.
- **Location:** A08 - Assembly Hall (Puzzle setup)
  - Required objects: `machine_console`, `clue_board_sequence`
  - Validation: ALL PRESENT - counts: {'machine_console': 3, 'clue_board_sequence': 1}
  - Preview: `exports/upgraded/previews/puzzles/PZ04_Assembly_Machine_Sequence.png`

## PZ05 - Symbol and Box Matching

- **Concept:** Packaging hall symbol/box match
- **Clue type:** `clue_board_symbols`
- **Clue text:** Board shows red square, blue circle, yellow triangle, green cross with order pips 1-4. Four boxes carry the same emblems.
- **Interaction:** Four symbol boxes and the matching board at the packing station.
- **Solution:** Place boxes in order red (square), blue (circle), yellow (triangle), green (cross).
- **Location:** A09 - Packaging Hall (Puzzle setup)
  - Required objects: `clue_board_symbols`, `symbol_box_red`, `symbol_box_blue`, `symbol_box_yellow`, `symbol_box_green`
  - Validation: ALL PRESENT - counts: {'clue_board_symbols': 1, 'symbol_box_red': 1, 'symbol_box_blue': 1, 'symbol_box_yellow': 1, 'symbol_box_green': 1}
  - Preview: `exports/upgraded/previews/puzzles/PZ05_Symbol_and_Box_Matching.png`

## PZ06 - Valve and Pressure Gauge

- **Concept:** Maintenance workshop valve/pressure setup
- **Clue type:** `clue_board_gauges`
- **Clue text:** Three dials with coloured rims and needle angles: orange 30 deg, teal 0 deg, red 60 deg. Manifold wheels use the same colours.
- **Interaction:** Three colour valve wheels and three gauges on the manifold, plus the large pressure gauge.
- **Solution:** Set each valve until its gauge needle matches the clue board angle.
- **Location:** A12 - Maintenance Workshop (Puzzle setup)
  - Required objects: `valve_manifold`, `pressure_gauge`, `clue_board_gauges`
  - Validation: ALL PRESENT - counts: {'valve_manifold': 1, 'pressure_gauge': 1, 'clue_board_gauges': 1}
  - Preview: `exports/upgraded/previews/puzzles/PZ06_Valve_and_Pressure_Gauge.png`

## PZ07 - Power Switch Arrangement

- **Concept:** Power station electrical switch order
- **Clue type:** `clue_board_switches`
- **Clue text:** Four coloured switch tiles with alternating lever direction and order pips 1-4: blue, orange, red, green.
- **Interaction:** Four large lever switches on the switchboard, left to right blue, orange, red, green.
- **Solution:** Throw the levers up/down in the order shown on the board.
- **Location:** A13 - Power Station (Puzzle setup)
  - Required objects: `switchboard`, `clue_board_switches`
  - Validation: ALL PRESENT - counts: {'switchboard': 1, 'clue_board_switches': 1}
  - Preview: `exports/upgraded/previews/puzzles/PZ07_Power_Switch_Arrangement.png`

## PZ08 - Experiment ID and Archive Access

- **Concept:** Research wing experiment identification and memory archive access
- **Clue type:** `clue_board_experiment`
- **Clue text:** Three specimen tubes: green, blue, red; blue is highlighted.
- **Interaction:** Research lab console, three specimen containers, then the memory archive terminal in A22.
- **Solution:** Identify blue in A19, then confirm blue at the A22 memory archive terminal.
- **Location:** A19 - Research Wing (Experiment identification)
  - Required objects: `lab_console`, `clue_board_experiment`, `experiment_container`, `experiment_container_blue`, `experiment_container_red`
  - Validation: ALL PRESENT - counts: {'lab_console': 1, 'clue_board_experiment': 1, 'experiment_container': 1, 'experiment_container_blue': 1, 'experiment_container_red': 1}
  - Preview: `exports/upgraded/previews/puzzles/PZ08_A19_Experiment_identification.png`
- **Location:** A22 - Memory Archive (Memory archive access)
  - Required objects: `memory_archive`, `lab_console`, `clue_board_experiment`
  - Validation: ALL PRESENT - counts: {'memory_archive': 1, 'lab_console': 1, 'clue_board_experiment': 1}
  - Preview: `exports/upgraded/previews/puzzles/PZ08_A22_Memory_archive_access.png`

