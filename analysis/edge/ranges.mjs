// Uncertain inputs at both ends of their range, per limit. Each entry: [what is moved, a function that moves it and returns the way back]. Shared by results.mjs (crossings) and life/fatigue/run.mjs (lives).
import { cap } from './machine.mjs';
export const put = (o, v) => { const w = o.value; o.value = v; return () => { o.value = w; }; };
const L = cap.laminate, slope = m => { const k = ['glass_uni_te', 'glass_triax_root'], w = k.map(x => L[x].m); k.forEach(x => { L[x].m = m; }); return () => k.forEach((x, i) => { L[x].m = w[i]; }); }, S = cap.stud, B = cap.main_bearing, W = cap.weld, Z = cap.pile_side, G = cap.safety;
const laminate = [['laminate factor 1.35', () => put(G.gm_laminate_fatigue, 1.35)], ['laminate factor 2.0', () => put(G.gm_laminate_fatigue, 2)], ['glass slope 9', () => slope(9)], ['glass slope 12', () => slope(12)]];
// ground: how deep below the seabed a clamped pile would have to be held, and the same for machines on springs: their stiffness
const both = (d, k) => { const a = put(Z.clamped_below_seabed_in_diameters, d), b = put(Z.ground_stiffness, k); return () => { a(); b(); }; };
export const RANGE = {
  edge_fatigue_trailing_edge: laminate, edge_fatigue_root_laminate: laminate, fatigue_root_laminate_worst: laminate,
  root_studs_same_bolt: [['stud stress 25 percent higher', () => { const a = put(S.pull_MPa_per_kN, 0.0478), b = put(S.bending_MPa_per_kN, 0.0379); return () => { a(); b(); }; }], ['pull by hand', () => put(S.pull_MPa_per_kN, 0.0287)], ['bending counted in full', () => put(S.bending_counted, 1.6645)], ['steel class 71, if tested', () => put(S.detail_category_MPa, 71)]],
  main_bearing_as_published: [['rating 20 MN', () => put(B.C_MN_at_ref, 20)], ['rating 45 MN', () => put(B.C_MN_at_ref, 45)]],
  main_bearing_two_tapered_rows: [['rating 14 percent lower', () => put(B.team_C_MN_at_ref, B.team_C_MN_at_ref.range[0])], ['rating of the lamina model, 10 percent higher', () => put(B.team_C_MN_at_ref, B.team_C_MN_at_ref.range[1])]],
  tower_base_weld: [['steel factor 1.0', () => put(G.gm_steel_fatigue, 1)], ['steel factor 1.25', () => put(G.gm_steel_fatigue, 1.25)]],
  pile_weld_mudline: [['whole damage allowed', () => put(W.damage_limit_pile, 1)]],
  pile_weld_side_waves: [['damping 0.5 percent', () => put(Z.damping_across_the_wind_pct, 0.5)], ['damping 1.5 percent', () => put(Z.damping_across_the_wind_pct, 1.5)], ['firmer ground', () => both(1.0, 1.5)], ['softer ground', () => both(2.5, 0.65)]],
  spar_cap_strain: [['laminate factor 1.74', () => put(G.gm_carbon_static, 1.74)], ['laminate factor 2.43', () => put(G.gm_carbon_static, 2.43)]], flapwise_ultimate_root: [['laminate factor 1.9', () => put(G.gm_laminate_static, 1.9)]],
  tower_shell_gust: [['rougher shell, class C', () => put(cap.tower_shell.reduction_by_slenderness, cap.tower_shell.class_C.value)], ['no buckling, yield alone', () => put(cap.tower_shell.reduction_by_slenderness, [[0, 1], [1000, 1]])]],
  pitch_bearing_static: [['80 mm balls', () => put(cap.pitch_bearing.ball_mm_at_ref, 80)], ['150 mm balls', () => put(cap.pitch_bearing.ball_mm_at_ref, 150)]], pitch_bearing_wear: [['50 small sweeps', () => put(cap.pitch_bearing.small_sweeps_allowed, 50)]],
};
