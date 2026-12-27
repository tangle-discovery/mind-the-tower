// A part's name as a person says it, what it is made of, what can be followed from it, and what the visitor may take in hand.
const SAY = { hv: '66 kV', lv: '3.3 kV', tp: 'collar', f0: 'pile joint', gis: '66 kV switch', igbt: 'power switch', ct: 'current sensor', row1: 'front row', row2: 'rear row', no: 'no', mw: 'MW', din: 'DIN', sfa: '', vhf: 'VHF', dc: 'direct current', ac: 'AC', j: 'J' };
// the parts that strangers touch first, in the words of a visitor
const NICE = [
 [/^(spar_cap_plank_suction|spar_cap_plank_pressure)$/, 'Carbon strip, the backbone of the blade'], [/^(gelcoat_suction|gelcoat_pressure)$/, 'Skin of the blade'], [/^(suction_shell_.*laminate)$/, 'Blade wall, sucked side'], [/^(pressure_shell_.*laminate)$/, 'Blade wall, pushed side'],
 [/^(main_web_.*)$/, 'Main wall inside the blade'], [/^(front_web_.*)$/, 'Front wall inside the blade'], [/^(rear_web_.*)$/, 'Rear wall inside the blade'], [/^(root_insert)$/, 'Steel socket in the blade root'],
 [/^(blade_stud_m48)$/, 'Blade bolt'], [/^(lightning_down_conductor)$/, 'Lightning cable'], [/^(tower_can)$/, 'Ring of the tower wall'], [/^(ring_weld)$/, 'Weld between two rings of the tower'],
 [/^(long_weld)$/, 'Long seam of one tower ring'], [/^(outside_coat)$/, 'Paint outside'], [/^(inside_coat)$/, 'Paint inside'], [/^(joint_stud)$/, 'Bolt of this joint'],
 [/^(flange_upper|flange_lower)$/, 'Flange inside the tower'], [/^(damper_plate)$/, 'Swinging block against the sway'], [/^(bedplate_casting)$/, 'The great casting'], [/^(yaw_outer_ring|yaw_inner_ring)$/, 'Ring the house turns on'],
 [/^(yaw_ball)$/, 'Ball under the house'], [/^(yaw_pinion)$/, 'Pinion that turns the house'], [/^(tower_stud)$/, 'Bolt to the tower'], [/^(yaw_brake_disc)$/, 'Disc that holds the house still'],
 [/^(nose)$/, 'The nose, an axle that stands still'], [/^(main_shaft)$/, 'The shaft, a turning tube'], [/^(rotor_rim)$/, 'Drum that carries the magnets'], [/^(magnet_block)$/, 'Magnet'],
 [/^(pole_carrier)$/, 'Slide under a row of magnets'], [/^(frame_stud)$/, 'Bolt of the stator'], [/^(tooth_coil_copper)$/, 'Copper of one coil'], [/^(tooth_coil_insulation)$/, 'Skin of one coil'],
 [/^(lamination_packet)$/, 'Packet of thin steel sheets'], [/^(connection_ring_phase_.*)$/, 'Ring that collects the current'], [/^(hub_casting)$/, 'The hub'], [/^(hub_shaft_stud)$/, 'Bolt from hub to shaft'],
 [/^(pitch_bearing_(inner|outer).*)$/, 'Ring the blade turns in'], [/^(pitch_bearing_stud)$/, 'Bolt of the blade bearing'], [/^(spinner_(panel|nose)_(gelcoat|core|inside))$/, 'Nose cone'], [/^(pile_can)$/, 'Ring of the pile'],
 [/^(collar_can)$/, 'Ring of the yellow collar'], [/^(j_tube)$/, 'Pipe for the sea cable'], [/^(array_cable_66kv)$/, 'Sea cable'], [/^(sea_bed)$/, 'The sea bed'],
 [/^(f0_stud_m80|f0_nut)$/, 'Bolt between pile and collar'], [/^(roof_panel_.*)$/, 'The roof'], [/^(hoop_rib_.*)$/, 'Rib of the cover'], [/^(lower_panel_.*)$/, 'Lower half of the cover'],
 [/^(tank_cooling_fin)$/, 'Cooling fin of the transformer'], [/^(high_voltage_winding_disc)$/, 'Winding, 66 000 volt side'], [/^(low_voltage_winding_turn)$/, 'Winding, 3300 volt side'], [/^(igbt_module)$/, 'Power switch'],
 [/^(cooler_tube|cooler_fin.*)$/, 'Cooler']];
export function plain(name) {
  const say = NICE.find(([p]) => p.test(name)); if (say) return say[1];
  let w = name.split('_'), tail = ''; w = w.filter(x => { if (/^row[12]$/.test(x)) { tail = `, ${SAY[x]}`; return false; } if (/^(half|assy|pack|class|run)$/.test(x) && w.length > 2) return false; return true; });
  const t = w.map(x => SAY[x] ?? (/^(m|dn)\d+$/.test(x) ? x.toUpperCase() : /^\d+kv$/.test(x) ? x.replace('kv', ' kV') : x)).filter((x, i, a) => x && a.indexOf(x) === i).join(' ') + tail; return t[0].toUpperCase() + t.slice(1);
}
const MAT = [[/^cast_raw|^cast_paint/, 'Cast iron'], [/^(machined|turned)$/, 'Steel, turned'], [/^ground$/, 'Steel, ground'], [/^steel_plate/, 'Rolled steel plate'], [/^steel/, 'Steel'], [/^galvanised/, 'Steel, dipped in zinc'], [/^stainless/, 'Stainless steel'], [/^bolt/, 'Bolt steel'], [/^weld/, 'Weld metal'], [/^rust/, 'Rust'], [/^primer/, 'Red primer'], [/^paint|^marking/, 'Painted steel'], [/^copper_enamel/, 'Copper in enamel'], [/^copper/, 'Copper'], [/^brass/, 'Brass'], [/^bronze/, 'Bronze'], [/^alu/, 'Aluminium'], [/^lamination/, 'Thin sheets of electrical steel'], [/^magnet/, 'Neodymium magnet, nickel coated'], [/^mica/, 'Mica tape in resin'], [/^resin/, 'Cast resin'], [/^porcelain/, 'Porcelain'], [/^rubber/, 'Rubber'], [/^hose/, 'Hose'], [/^cable/, 'Cable'], [/^plastic/, 'Plastic'], [/^gelcoat/, 'Gelcoat on glass'], [/^laminate/, 'Glass and resin'], [/^carbon/, 'Carbon and resin'], [/^foam/, 'Foam'], [/^balsa/, 'Balsa wood'], [/^adhesive/, 'Glue'], [/^grease/, 'Grease'], [/^oil/, 'Oil'], [/^wood/, 'Timber'], [/^glass/, 'Glass'], [/^anode|^zinc/, 'Aluminium, there to be eaten'], [/^sand|^rock|^stone/, 'Sand and stone']];
export const stuff = mat => MAT.find(([p]) => p.test(mat))?.[1] || '';
// what flows through a part: the first line that fits wins
const WAY = [
 ['oil', /^services\/(hydraulic_(?!drip)|accumulator|pressure_filter|gear_pump|return_filter|valve_(manifold|body|coil)|yaw_brake_hose|pump_motor)|^bedplate\/(caliper|brake_|ring_main)|^stator\/(brake_oil|brake_hose|brake_accum)/],
 ['heat', /^stator\/(cooler_(fin|tube)|fan_|filter_|air_baffle|lamination|duct_spacer|slot_|head_)|^cooling\/(cooler_(fin|tube|header)|air_|hot_air|fan_|plug_fan|silencer|damper|round_duct|fresh_air)|^cover\/(louvre|inlet_louvre|rear_louvre)|^gen_rotor\/(rim_cooling_fin|back_fan_rib)|^electrical\/(tank_cooling_fin|ester_|cold_plate)/],
 ['water', /^cooling\/|^stator\/(ring_main|cooler_|main_)|^electrical\/(water_|coolant_)/],
 ['current', /^gen_rotor\/(magnet_|pole_)|^stator\/(tooth_coil|coil_lead|connection_ring|phase_|star_|terminal_|series_|segment_link|lead_)|^electrical\/|^tower\/(hv_|loom_)|^foundation\/(array_cable|cable_|j_tube|hang_off|core_)/],
 ['force', /^blade\/|^hub\/(hub_|pitch_bearing|pitch_roller|pitch_ball|blade_)|^main_bearing\/(main_shaft|shaft_|nose|tapered|inner_ring|outer_ring|clamp_ring|cage|inner_spacer|preload)|^bedplate\/(bedplate_|yaw_(outer|inner|ball|ring|brake_disc)|tower_stud|ball_)|^gen_rotor\/joint|^tower\/(tower_can|joint_|flange_|ring_weld|long_weld|tower_top|outside_coat|torque)|^foundation\/(pile_|tp_|f0_|driving|skirt|sea_bed|soil)/]];
export const wayOf = (sub, name) => WAY.find(([, p]) => p.test(`${sub}/${name}`))?.[0] || null;
// what the visitor may take in hand; the gesture is the app's
const HAND = [[/^(wind_vane|vane_fork|cup_anemometer|ultrasonic_sensor.*)$/, 'Pull me round, and the wind comes from there. Pull me up, and it blows harder.'], [/^(yaw_pinion|drive_motor|drive_stage.*|drive_flange|drive_fan_cowl)$/, 'Take me in your hand and turn the whole house out of the wind.'], [/^pitch_(motor|drive|pinion).*/, 'Hold me, and the blades are yours.']];
export const handOf = name => HAND.find(([p]) => p.test(name))?.[1] || '';
