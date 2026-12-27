# What happens when the dial is turned

Made by `python machine/dial.py`; do not edit. Only `rotor_diameter_m` is set. Power, hub height and depth follow by the rule in `tools/another.mjs`, the model and the tower are worked out again, then every subsystem is built. "Stays at 242 m size" lists machine parts over a thousandth of their subsystem's volume; the number is their share in percent; for a ship, a bottle or a bought cabinet that is right, for a casting or a winding it is not. The vessel is a real ship and does not belong to the machine.

## 120 m, 0.496 times the reference

10 of 14 subsystems build.

- machine.json: rotor_diameter_m 120, rated_power_MW 3.69, tip_speed_m_s 95, hub_height_m 89, water_depth_m 30
- model: derived again
- support: tower and pile sized again

| Subsystem | Builds | Pieces, at 242 m | Stays at 242 m size | Made for people, but scaled | Bolts off the series |
|---|---|---|---|---|---|
| hub | yes | 8,584, 8,654 | pitch_capacitor 0.6, pitch_converter 0.2 | spinner_nose_hatch | hub_land_nut_seat, hub_shaft_stud, pitch_bearing_stud, pitch_gearbox_flange_nut, pitch_gearbox_stage_bolt_1, pitch_gearbox_stage_bolt_2 and 3 more |
| blade | yes | 5,763, 6,570 | none | none | blade_nut_ring_segment |
| main_bearing | yes | 4,301, 4,297 | none | none | shaft_flange_jacking_screw, rotor_lock_nut, nose_stud_inner, nose_stud_outer, nose_stud_inner_nut, nose_stud_outer_nut and 7 more |
| gen_rotor | yes | 13,147, 13,147 | none | climbing_rung, rung_stay, front_step_pad, man_way_net, man_way_sleeve, man_hole_frame and 2 more | none |
| stator | yes | 14,378, 14,378 | none | manway_rim, web_rung, bay_lamp, bay_lamp_base, manway_cover, manway_window and 13 more | clamping_stud, dovetail_bolt, brake_bleed_screw, hydraulic_port_nut, probe_box_lid_screw |
| bedplate | yes | 5,907, 5,906 | none | floor_hatch_frame, floor_hatch_lid, floor_hatch_hinge, door_louvre, door_hinge, door_handle and 14 more | caliper_bleed_screw |
| electrical | yes | 13,987, 13,999 | core_limb_packet 7.0, core_yoke_packet 6.7, high_voltage_winding_disc 6.5, dc_link_capacitor 6.1, low_voltage_winding_turn 3.5, core_middle_limb_packet 3.1 and 83 more | none | none |
| cooling | **no:** ManifoldError: Manifold constructed with invalid parameters (rod, line 63) |  | | | |
| services | **no:** ManifoldError: Manifold constructed with invalid parameters (box, line 650) |  | | | |
| access | **no:** IndexError: index -1 is out of bounds for axis 0 with size 0 (lad, line 342) |  | | | |
| cover | yes | 4,333, 5,957 | hoist_field 0.3, sensor_junction_box 0.1 | belly_hatch_coaming | none |
| tower | yes | 5,006, 6,494 | hv_switchgear_bay 2.0, tower_controller 0.4, low_voltage_board 0.4, opening_trimmer 0.2, gas_tank 0.2, dehumidifier 0.1 | none | none |
| foundation | **no:** ManifoldError: Manifold constructed with invalid parameters (extrude, line 37) |  | | | |
| vessel | yes | 3,774, 3,776 | deck_container 19.6, generator_engine 4.6, day_tank 4.4, bulk_tank 4.3, helideck_plate 4.1, battery_module 3.2 and 77 more | none | none |

## 280 m, 1.1573 times the reference

12 of 14 subsystems build.

- machine.json: rotor_diameter_m 280, rated_power_MW 20.1, tip_speed_m_s 95, hub_height_m 169, water_depth_m 30
- model: derived again
- support: NOT sized: support: bolt M93 asked for, larger than M90; the flange idea stops here (rotor too large)

| Subsystem | Builds | Pieces, at 242 m | Stays at 242 m size | Made for people, but scaled | Bolts off the series |
|---|---|---|---|---|---|
| hub | yes | 8,675, 8,654 | pitch_capacitor 0.6, pitch_converter 0.2 | spinner_nose_hatch | hub_land_nut_seat, drive_bracket_bolt, drive_bracket_bolt_mark, pitch_gearbox_flange_bolt, pitch_gearbox_flange_nut, centre_star_foot_bolt and 2 more |
| blade | yes | 6,741, 6,570 | none | none | blade_nut_ring_segment |
| main_bearing | yes | 4,297, 4,297 | none | none | shaft_flange_jacking_screw, locking_disc_screw, rotor_lock_screw, rotor_lock_nut, rotor_lock_washer, nose_stud_inner and 8 more |
| gen_rotor | yes | 13,147, 13,147 | none | climbing_rung, rung_stay, front_step_pad, man_way_net, man_way_sleeve, man_hole_frame and 2 more | none |
| stator | yes | 14,378, 14,378 | none | manway_rim, web_rung, bay_lamp, bay_lamp_base, manway_cover, manway_window and 15 more | clamping_stud, dovetail_bolt, brake_bleed_screw, hydraulic_port_nut, probe_box_lid_screw |
| bedplate | yes | 5,906, 5,906 | none | floor_hatch_frame, floor_hatch_lid, floor_hatch_hinge, door_louvre, door_hinge, door_handle and 14 more | caliper_bleed_screw |
| electrical | **no:** ManifoldError: Manifold constructed with invalid parameters (box, line 16) |  | | | |
| cooling | yes | 9,751, 9,752 | silencer_wool 10.9, air_unit_panel 6.4, silencer_pod 4.0, air_box_floor 4.0, fill_tank 3.9, air_box_lid 3.6 and 64 more | none | none |
| services | yes | 7,411, 7,389 | fire_gas_bottle 13.3, transport_case 8.1, waste_oil_drum 6.4, grease_barrel 5.8, hydraulic_oil 5.0, network_unit 4.3 and 71 more | none | none |
| access | yes | 9,192, 8,813 | web_stiffener 2.0, end_plate 1.9, connection_plate 1.8, hoist_drum 0.7, beam_cap_plate 0.7, hoist_gearbox 0.4 and 13 more | none | none |
| cover | yes | 6,338, 5,957 | hoist_field 0.3, sensor_junction_box 0.1 | belly_hatch_coaming | none |
| tower | yes | 6,736, 6,494 | tower_can 77.5, flange_upper 3.1, outside_coat 2.4, flange_lower 2.1, inside_coat 2.0, hv_switchgear_bay 2.0 and 9 more | none | none |
| foundation | **no:** IndexError: list index out of range (wall_at, line 25) |  | | | |
| vessel | yes | 3,778, 3,776 | deck_container 19.6, generator_engine 4.6, day_tank 4.4, bulk_tank 4.3, helideck_plate 4.1, battery_module 3.2 and 77 more | none | none |
