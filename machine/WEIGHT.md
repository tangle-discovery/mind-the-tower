# What the machine weighs, from its solids

Made by `python machine/weigh.py`; do not edit. Rotor 242 m. Volume of every closed solid times a density a material. Every number below is computed, the densities are listed at the end with their kind.

## Is the reference too light?

Before anything was drawn we wrote: "Turning masses into real parts finds at least one place where the reference is too light." **It came true: one place beyond doubt, the bedplate. One by a small margin, the tower. One is a misprint in a table, the main bearings.** Heavier in our drawing proves nothing by itself, so a place counts only when a calculation on file shows that the published part cannot do its job.

| Place | Ours | Report | What is wrong with the light one | Where |
|---|---|---|---|---|
| Bedplate | 165 t | 74 t, its workbook 42 t | the published tube goes oval: 250 to 500 MPa at rest, without wind, where the report allows 200. It was loaded with the reference's own machine | `analysis/nacelle/bedplate_mass.md`, `faults.md` F35 |
| Tower | 1,376 t | 860 t | in a gust that turns, the published tower is over its limit at its thinnest ring, 119 m up: 2.0 times with the usual safety factors, 1.4 without any | `analysis/edge/sizes.csv`, `analysis/edge/shell_cure.csv` |
| Main bearings | 55 t | 7.9 t | the printed table is too light; the workbook of the same machine has 61.6 t | table 5-1, page 26, against `reference/iea15.json` |

**The tower needs far less than ours carries.** Curing that ring and the ones beside it takes 100 to 150 t of steel (127 t in our own sum, 12 t if no safety factor is asked), not the 516 t by which ours is heavier. The other 389 t: about 259 t of thicker shell, because 8 of the 10 rings are as thick as the life of their ring welds asks in our own sum; 99 t of flanges and studs, 40 t of sway damper and 49 t of decks, cables, lift and cabinets, less the 56 t (7 percent) that the report allows for all fittings.

**The hub, 247 t against 190 t, part by part.** The report prints one number without a split; it says only that the shell was sized for an emergency stop and that the pitch system comes from a regression (pages 25 and 26).

| In our hub | Tonnes | In the report's 190 t |
|---|---|---|
| casting | 108.1 | in the 190, without its own number. The workbook has 21.4 t for the same shell |
| pitch bearings, three | 76.8 | in the 190 as part of "pitch system", from a regression |
| pitch drives, twelve | 15.8 | the same regression |
| stiffener plates under the blades | 14.3 | not named |
| spinner | 10.3 | not named; the workbook has 47.6 t for pitch system and spinner together |
| studs, screws and nuts | 9.2 | not named |
| brackets that hold the drives | 5.2 | not named |
| cabinets, platforms, slip ring, cables, grease | 7.7 | not named |

So 47 t of ours have no name in the report, and that is most of the 57 t between us. For the rest there is nothing to set beside them: one of the authors has since written that table 5-1 "should not be considered at all" (issue 74 of the repository, `knowledge/first.md`), and the number that stayed, 69 t in the workbook, is lighter still.

**A place this table cannot show, because the report does not split its hub.** The workbook's hub shell weighs 21.4 t. By the rotor engineer's calculation it carries about a third of the bending that the worst gust puts on one blade root, even if its iron shared the load perfectly; the lightest shell that held weighs 111 t (`analysis/rotor/hub_mass.md`). Ours is 108 t from the solids.

Heavier here, but not shown to fail there: the turret nose (44 t against 11 t) and the main shaft (45 t against 16 t) follow from bearings of 3.4 m that we chose. The pile (2,007 t against 1,318 t) is thicker for weld life in our sums. Blades (230 t against 196 t) carry root steel, glue and lightning gear that the beam table does not list. "Misc. equipment" of 50 t in the report is a lump; its workbook adds up to 121 t, we have 127 t.

And the other way round: the report gives more than we needed to the generator stator (227 t, ours 168 t) and to the yaw system (100 t, ours 59 t).

Not weighed: oil and ester inside tanks, water in pipes, paint thinner than a drawn skin.

| Part of the machine | Ours, t | of that on a guessed density, t | Report 2020, t | Ours over report | Workbook of the reference, t | Where the report says it |
|---|---|---|---|---|---|---|
| yaw system | 59.2 | 1.0 | 100.0 | 0.59 | 28.2 | NREL/TP-5000-75698, table 5-1, page 26 |
| turret nose | 43.9 | 0.0 | 11.4 | 3.85 | 10.9 | NREL/TP-5000-75698, table 5-1, page 26 |
| generator stator | 167.7 | 0.9 | 226.6 | 0.74 | 238.5 | NREL/TP-5000-75698, table 5-1, page 26 |
| generator rotor | 161.3 | 0.0 | 145.0 | 1.11 | 130.3 | NREL/TP-5000-75698, table 5-1, page 26 |
| main shaft | 45.2 | 0.0 | 15.7 | 2.87 | 15.7 | NREL/TP-5000-75698, table 5-1, page 26 |
| hub | 247.4 | 2.4 | 190.0 | 1.30 | 69.0 | NREL/TP-5000-75698, table 5-1, page 26 |
| bedplate | 164.6 | 0.0 | 74.3 | 2.22 | 42.3 | NREL/TP-5000-75698, table 5-1, page 26: 70.329 and its flange 3.946 |
| main bearings | 54.7 | 0.1 | 7.9 | 6.93 | 61.6 | NREL/TP-5000-75698, table 5-1, page 26: 2.230 and 5.664 |
| cover, floors, electrics, cooling, stores | 126.9 | 8.6 | 50.0 | 2.54 | 121.2 | NREL/TP-5000-75698, table 5-1, page 26, "Misc. equipment" |
| blades | 230.4 | 0.6 | 195.8 | 1.18 | 203.8 | the same report, 65.25 t a blade, page 8 |
| tower | 1376.5 | 18.9 | 860.0 | 1.60 | 853.5 | the same report, page 5, with 7 percent for fittings |
| monopile and transition piece | 2006.7 | 2.3 | 1318.0 | 1.52 | 1310.0 | the same report, page 5, with 100 t for the transition piece |

**Nacelle with yaw system, without hub and blades: 823 t, centre 3.50 m upwind of the tower axis, +0.07 m to the left looking downwind, 4.21 m over the tower top.** Table 5-1 prints 631 t at 3.95 m and 3.35 m ("Nacelle total minus hub").

**What turns (blades, hub, main shaft, generator rotor): 684 t, centre 11.12 m upwind, 5.52 m over the tower top**, blades unbent, one up.

**Hub and blades: 478 t, centre 12.93 m upwind, 5.70 m over the tower top.**

**Everything on the tower: 1301 t, centre 6.96 m upwind, 4.76 m over the tower top.** The report prints 1,017 t (page 5); its workbook 946 t, 7.32 m and 4.60 m.

## By subsystem

Sea bed, scour stones, growth and gear on loan are left out. So is the ship: its engines, containers and cabins are drawn as full blocks and would weigh too much.

| Subsystem | Tonnes | Pieces | The five heaviest kinds, t |
|---|---|---|---|
| hub | 247.4 | 10,229 | hub_casting 107.7, pitch_bearing_inner 33.9, pitch_bearing_outer_upper 28.0, pitch_stiffener_plate 14.3, pitch_bearing_outer_lower 11.6 |
| blade | 230.4 | 6,570 | spar_cap_plank_suction 19.2, spar_cap_plank_pressure 19.1, trailing_edge_glass 15.6, pressure_shell_outer_laminate 14.2, suction_shell_outer_laminate 14.2 |
| main_bearing | 143.8 | 4,297 | nose 42.2, main_shaft 42.2, inner_ring_row1 7.7, inner_ring_row2 7.7, outer_ring_row1 7.6 |
| gen_rotor | 161.3 | 16,188 | rotor_rim 78.4, magnet_block 23.7, box_back_plate 13.3, box_front_plate 10.9, hub_ring 5.5 |
| stator | 167.7 | 14,844 | lamination_packet 58.3, tooth_coil_copper 23.1, stator_rim_plate 17.8, stator_tube 12.3, spider_plate_downwind 10.8 |
| bedplate | 226.7 | 5,852 | bedplate_casting 163.1, yaw_inner_ring 15.3, yaw_outer_ring 12.1, yaw_brake_disc 4.5, yaw_pinion 4.2 |
| electrical | 35.9 | 13,876 | high_voltage_winding_disc 4.2, core_limb_packet 3.8, core_yoke_packet 3.7, low_voltage_winding_turn 2.3, core_middle_limb_packet 1.7 |
| cooling | 14.3 | 10,061 | pipe_and_duct_beam 0.9, flange_dn150 0.6, hot_air_duct 0.6, round_duct 0.5, cooler_tube 0.4 |
| services | 9.1 | 8,036 | fire_gas_bottle 0.6, rope_bag 0.5, cabinet_frame 0.4, strut_upright 0.3, tray_cable 0.2 |
| access | 38.3 | 8,813 | main_girder 3.8, deck_beam 3.0, column 2.7, cross_beam 2.7, floor_plate 2.0 |
| cover | 26.3 | 9,220 | roof_panel_laminate 4.6, lower_panel_laminate 3.6, hoop_rib_laminate 1.7, deck_grating 1.6, deck_main_beam 1.6 |
| tower | 1,376.5 | 6,494 | tower_can 1,189.0, flange_upper 47.1, damper_plate 34.9, flange_lower 32.0, joint_stud 11.6 |
| foundation | 2,006.7 | 6,319 | pile_can 1,522.2, tp_can 139.8, driving_shoe 110.4, tp_skirt 56.9, anode_cage_ring 28.8 |

## Second method: the same part in the designers' own lists

The lists in `cad/*/parts.csv` come from other drawings, made with other code (exact solids in a CAD kernel). The main dimensions are the same, so this checks the volumes and the densities, not the design. Same part, two ways:

| Part | From these solids, t | Designer's list, t | Ratio |
|---|---|---|---|
| main shaft | 42.2 | 40.7 | 1.04 |
| nose | 42.2 | 42.0 | 1.00 |
| bedplate | 163.1 | 163.9 | 1.00 |
| rotor rim | 82.4 | 76.9 | 1.07 |
| magnet row | 23.7 | 23.9 | 0.99 |
| stator core | 58.3 | 57.9 | 1.01 |
| yaw inner ring | 15.3 | 15.3 | 1.00 |
| yaw outer ring | 12.1 | 12.0 | 1.01 |
| hub | 107.7 | 111.3 | 0.97 |
| tower section | 1189.0 | 1198.2 | 0.99 |
| pile shell | 1522.2 | 1603.0 | 0.95 |
| tp shell | 139.8 | 140.2 | 1.00 |
| sway damper block | 34.9 | 35.3 | 0.99 |

## Densities

| Material | kg/m3 | Kind | From |
|---|---|---|---|
| adhesive | 1100 | published | reference/iea15.json, material table of the reference machine, adhesive |
| alu_fin | 2700 | handbook | aluminium |
| alu_tread | 2700 | handbook | aluminium |
| aluminium | 2700 | handbook | aluminium |
| antifouling | 7850 | published | reference/iea15.json, material table of the reference machine, steel_drive |
| balsa | 150 | handbook | end grain balsa |
| bolt_black | 7850 | published | reference/iea15.json, material table of the reference machine, steel_drive |
| bolt_zinc | 7850 | published | reference/iea15.json, material table of the reference machine, steel_drive |
| brass | 8500 | handbook | brass |
| bronze | 8800 | handbook | tin bronze |
| busbar_red | 8900 | handbook | copper |
| cable_black | 2400 | assumed | copper cable with its jacket over the drawn outside diameter |
| cable_blue | 1900 | assumed | control cable, copper and plastic |
| cable_earth | 2400 | assumed | copper cable with its jacket over the drawn outside diameter |
| cable_grey | 1900 | assumed | control cable, copper and plastic |
| cable_orange | 2400 | assumed | copper cable with its jacket over the drawn outside diameter |
| cable_red | 2400 | assumed | copper cable with its jacket over the drawn outside diameter |
| canvas | 1000 | assumed | rope and strap |
| carbon | 1220 | published | reference/iea15.json, material table of the reference machine, CarbonUD. Pultruded plank is nearer 1550 to 1600; the reference value is kept so that like stands beside like |
| cast_paint_grey | 7200 | published | reference/iea15.json, material table of the reference machine, cast_iron |
| cast_paint_white | 7200 | published | reference/iea15.json, material table of the reference machine, cast_iron |
| cast_raw | 7200 | published | reference/iea15.json, material table of the reference machine, cast_iron |
| copper | 8900 | handbook | copper |
| copper_enamel | 8900 | handbook | copper |
| copper_tinned | 8900 | handbook | copper |
| data_plate | 7850 | published | reference/iea15.json, material table of the reference machine, steel_drive |
| edge_tape | 1200 | assumed | polyurethane shell |
| filter_paper | 300 | assumed | pleated paper in a frame |
| foam_core | 130 | published | reference/iea15.json, material table of the reference machine, medium_density_foam |
| foil | 2700 | handbook | aluminium |
| galvanised | 7850 | published | reference/iea15.json, material table of the reference machine, steel_drive |
| gelcoat | 1235 | published | reference/iea15.json, material table of the reference machine, Gelcoat |
| gelcoat_red | 1235 | published | reference/iea15.json, material table of the reference machine, Gelcoat |
| glass | 2500 | handbook | glass |
| grease | 920 | handbook | oil and grease |
| ground | 7850 | published | reference/iea15.json, material table of the reference machine, steel_drive |
| hose_black | 1400 | assumed | hose, rubber on steel wire |
| hose_braided | 1400 | assumed | hose, rubber on steel wire |
| insulation | 60 | assumed | mineral wool and closed cell foam, 40 to 100 |
| label_white | 1200 | handbook | plastics 1000 to 1400 |
| label_yellow | 1200 | handbook | plastics 1000 to 1400 |
| laminate | 1940 | published | reference/iea15.json, material table of the reference machine, glass_uni, glass_biax, glass_triax |
| lamination | 7650 | handbook | silicon steel sheet |
| lamp | 1200 | handbook | plastics 1000 to 1400 |
| lamp_green | 1200 | handbook | plastics 1000 to 1400 |
| lamp_red | 1200 | handbook | plastics 1000 to 1400 |
| machined | 7850 | published | reference/iea15.json, material table of the reference machine, steel_drive |
| magnet | 7600 | handbook | sintered NdFeB, 7500 to 7600 |
| marine_growth | 1100 | assumed | weed and mussels, in air |
| marking_red | 7850 | published | reference/iea15.json, material table of the reference machine, steel_drive |
| marking_white | 7850 | published | reference/iea15.json, material table of the reference machine, steel_drive |
| mica_tape | 1900 | handbook | mica glass tape in resin |
| oil | 920 | handbook | oil and grease |
| paint_blue | 7850 | published | reference/iea15.json, material table of the reference machine, steel_drive |
| paint_dark | 7850 | published | reference/iea15.json, material table of the reference machine, steel_drive |
| paint_deck | 7850 | published | reference/iea15.json, material table of the reference machine, steel_drive |
| paint_green | 7850 | published | reference/iea15.json, material table of the reference machine, steel_drive |
| paint_grey | 7850 | published | reference/iea15.json, material table of the reference machine, steel_drive |
| paint_orange | 7850 | published | reference/iea15.json, material table of the reference machine, steel_drive |
| paint_red | 7850 | published | reference/iea15.json, material table of the reference machine, steel_drive |
| paint_tower | 7850 | published | reference/iea15.json, material table of the reference machine, steel_drive |
| paint_white | 7850 | published | reference/iea15.json, material table of the reference machine, steel_drive |
| paint_yellow | 7850 | published | reference/iea15.json, material table of the reference machine, steel_drive |
| plastic_black | 1200 | handbook | plastics 1000 to 1400 |
| plastic_blue | 1200 | handbook | plastics 1000 to 1400 |
| plastic_grey | 1200 | handbook | plastics 1000 to 1400 |
| plastic_red | 1200 | handbook | plastics 1000 to 1400 |
| plastic_white | 1200 | handbook | plastics 1000 to 1400 |
| plastic_yellow | 1200 | handbook | plastics 1000 to 1400 |
| polycarbonate | 1200 | handbook | plastics 1000 to 1400 |
| porcelain | 2400 | handbook | porcelain |
| primer_red | 7850 | published | reference/iea15.json, material table of the reference machine, steel_drive |
| resin | 1150 | published | reference/iea15.json, material table of the reference machine, resin |
| rock | 2650 | handbook | granite |
| rope | 1000 | assumed | rope and strap |
| rubber | 1200 | handbook | rubber |
| rust | 7850 | published | reference/iea15.json, material table of the reference machine, steel_drive |
| sand | 2000 | handbook | wet sand |
| screen | 1200 | handbook | plastics 1000 to 1400 |
| silicone_grey | 1200 | handbook | silicone rubber |
| stainless | 7900 | handbook | stainless 1.4404 |
| steel_hot | 7850 | published | reference/iea15.json, material table of the reference machine, steel_drive |
| steel_plate | 7850 | published | reference/iea15.json, material table of the reference machine, steel_drive |
| steel_worn | 7850 | published | reference/iea15.json, material table of the reference machine, steel_drive |
| turned | 7850 | published | reference/iea15.json, material table of the reference machine, steel_drive |
| weld | 7850 | published | reference/iea15.json, material table of the reference machine, steel_drive |
| wood | 600 | handbook | timber |
| zinc_anode | 2750 | handbook | Al-Zn-In anode metal; the material name says zinc, offshore anodes are aluminium |

### Drawn full, hollow or mixed in truth (all assumed)

| Subsystem | Kinds | Mean kg/m3 | Stands for | Together, t |
|---|---|---|---|---|
| access, bedplate, cooling, electrical, foundation, hub, services, stator, tower | crab_travel_motor, crane_travel_motor, crane_travel_motor_cable_gland, crane_travel_motor_fan_cowl, davit_slew_gear_motor, davit_winch_motor, drive_motor, fan_motor and others | 5000 | motor: iron, copper and air | 3.96 |
| access, cooling, foundation, tower | crab_travel_gearbox, crane_travel_gearbox, davit_winch_gearbox, hoist_gearbox, traction_hoist, valve_gearbox | 5000 | gears in a housing with oil | 0.38 |
| tower | hv_switchgear_bay | 1100 | gas insulated 66 kV bay, about 1.4 t | 4.27 |
| tower | low_voltage_board, network_cabinet, tower_controller | 350 | electric cabinet, about 250 kg | 0.75 |
| tower | battery_cabinet | 1200 | lead batteries on shelves | 0.85 |
| tower | dehumidifier, rescue_box | 280 | sheet box with contents | 0.11 |
| tower | gas_tank | 700 | thin vessel with gas | 0.22 |
| tower | cabinet_plinth, hv_switchgear_plinth | 900 | folded frame | 0.23 |
| tower | oil_damper_body | 4500 | cylinder with oil | 0.45 |
| tower | pump_tank | 1300 | oil in sheet | 0.07 |
| tower | call_box, control_splice_box, emergency_lamp, junction_box, lamp_body, lamp_diffuser | 500 | hollow box | 0.10 |
| electrical, hub, services, tower | aerosol_extinguisher, extinguisher, extinguisher_bottle, hub_extinguisher | 1600 | bottle with powder | 0.14 |
| tower | lift_floor, lift_roof | 900 | sandwich plate | 0.05 |
| cooling | air_box_floor, air_box_front, air_box_lid, air_box_panel, air_unit_door, air_unit_panel | 420 | two skins of 1 mm sheet with wool between | 0.64 |
| cooling | silencer_pod | 200 | perforated sheet with wool | 0.00 |
| cooling | fill_tank | 150 | empty plastic tank | 0.03 |
| electrical | busbar_vessel, cable_connection_chamber, chamber_link_tube, circuit_breaker_vessel, disconnector_vessel | 900 | cast shell, conductor and gas | 0.29 |
| electrical | dc_link_capacitor, filter_capacitor | 1300 | film in resin | 0.62 |
| electrical | conservator | 1100 | thin tank, ester inside | 0.22 |
| electrical | roof_fan_housing | 700 | sheet box | 0.10 |
| electrical | auxiliary_drive, breaker_drive_housing, disconnector_drive | 1800 | spring drive in a box | 0.16 |
| electrical | battery_block_12v | 2300 | lead acid | 0.48 |
| electrical | voltage_transformer | 2500 | coil in resin and shell | 0.10 |
| electrical | cabinet_plinth | 1500 | folded frame | 0.17 |
| services | fire_gas_bottle | 1400 | steel bottle with gas at 300 bar | 0.65 |
| services | grease_barrel, oil_canister, waste_oil_drum | 950 | full drum | 0.41 |
| services | air_receiver, fire_control_panel, first_aid_box, hydraulic_junction_box, intercom_case, main_switch, network_cabinet, network_unit and others | 500 | sheet box or thin vessel with contents | 0.22 |
| services | spare_filter_box, spare_part_carton, transport_case | 300 | case with contents | 0.09 |
| services | accumulator_shell | 4000 | bottle with bladder and oil | 0.18 |
| services | flexible_air_duct | 40 | foil hose | 0.00 |
| access | emergency_lamp, hoist_control_box, lamp_housing, lamp_junction_box | 600 | hollow box | 0.18 |
| stator | bay_lamp, probe_box | 500 | hollow box | 0.08 |
| bedplate | drive_terminal_box, elbow_lamp_body, hub_feed_box | 700 | hollow box | 0.06 |
| main_bearing | nose_lamp_body, nose_lamp_glass, sensor_junction_box | 500 | hollow box | 0.01 |
| cover | cable_entry_box, camera, conductor_test_box, cover_plug_box, deck_edge_light, obstruction_light, obstruction_light_base, roof_lamp_body and others | 700 | hollow box | 0.16 |
| foundation | deck_lamp_head, extinguisher_box, fog_horn_emitter, inner_junction_box, inner_lamp_body, landing_flood_light, life_ring, measuring_box and others | 300 | hollow box or foam | 0.33 |
| foundation | battery_box, davit_power_unit | 1300 | box with contents | 0.51 |
| foundation | davit_column, davit_jib, davit_winch_drum | 2500 | drawn full, a welded box in truth | 1.06 |
