"""Step 7: assemble cross-report.json from the step outputs (no new computation except re-counting from them)."""
import json
from pathlib import Path

H = Path(__file__).resolve().parent
L = {n: json.loads((H / f'{n}_out.json').read_text(encoding='utf-8')) for n in ('s01', 's02', 's03', 's04', 's05', 's06')}
s01, s02, s03, s04, s05, s06 = (L[k] for k in ('s01', 's02', 's03', 's04', 's05', 's06'))


def eng(i):
    o = s03[str(i)]
    v = o['values']
    return {k: [round(x['value'], 6), x['cladder_rule'], x['sign_rule']] for k, x in v.items()} | {
        'key': o['key'], 'audit_E_value': o['audit']['E_value'][0], 'audit_R_range': o['audit']['R_range'],
        'cladder_rule_on_audit_R_range': o.get('audit_R_range_answers', {}).get('cladder_rule'),
        'sign_rule_on_audit_R_range': o.get('audit_R_range_answers', {}).get('sign_rule'),
        'lp_ranges': {k: [round(x['range'][0], 6), round(x['range'][1], 6), x['answers_cladder_rule']]
                      for k, x in o.get('lp_ranges_printed_quantities_fixed', {}).items()} or None}


rep = {
    'about': 'Per-task cross-check of our CLadder main-file findings against the audit file label_readings.csv '
             '(cladder-audit v1.0). Every number is computed by the scripts in this folder from the named inputs; '
             'counted on 2026-11-28, after the results.',
    'inputs': {
        'audit_file': 'D:/worldparts-data/external/cladder-audit-v1.0-download/label_readings.csv',
        'audit_sha256': s01['audit_sha256'], 'audit_git_blob': s01['audit_git_blob'], 'audit_bytes': s01['audit_bytes'],
        'main_file': 'D:/worldparts-data/external/cladder/full_v1.5_default.csv', 'main_sha256': s01['main_sha256'],
        'main_sha256_equals_audit_pin_d9f74e43...0676': s01['main_sha256'].startswith('d9f74e43') and s01['main_sha256'].endswith('0676'),
        'our_run': 'D:/worldparts-data/external/cladder-work/dev/items.jsonl (full main-file run of 2026-10-08)',
        'our_lists': 'C:/Users/raimo/world-model/_work/cladder-checks/lists/ (kind1 38, kind2 66, kind3 340)',
        'direction_recovery': 'code/research/opsbench/external/cladder/dev-predictions.json (109 not recovered)',
        'engine': 'C:/Users/raimo/world-model/_work/cladder-checks/checker/exact.py',
        'audit_code_read': 'scripts/readings.py and cladder_audit/solver.py at commit 6c10516 (v1.0), read through '
                           'raw.githubusercontent.com to stdout only'},
    'step1_mapping': {
        'rule': 'audit id = main-file id (column id of full_v1.5_default.csv)',
        'audit_rows': s01['audit_rows'], 'main_rows': s01['main_rows'], 'ids_unique': s01['audit_ids_unique'],
        'audit_ids_in_main': s01['audit_ids_in_main'],
        'rows_with_query_type_graph_label_rung_mismatch': s01['row_field_mismatches_all_rows'] or 0,
        'spaced_sample_rows_checked_in_full': len(s01['sample_25']), 'sample_all_equal': s01['sample_25_all_equal'],
        'sample_rows_with_numbers_printed_numbers_equal_our_run': f"{s01['sample_numbers_equal_dev']} of {s01['sample_with_numbers']}",
        'value_checks': {
            'arrowhead NDE/NIE audit E value = CLadder worked-solution formula on printed numbers (our run)':
                s02['c']['arrowhead_E_vs_worked_formula'],
            'ETT confounding audit E and R ranges = printed stratum differences (R widened by 0.01)':
                s04['ett_confounding_ranges_from_printed'],
            'exp_away audit E value = (1 - P(X=1)) * our sign formula': s04['exp_away_E_vs_(1-PX)*our_literal'],
            'audit band rule rebuilt (closed range contains the line)': s04['band_rule_check']}},
    'a_ett': {
        'audit_E_undecidable_ett_confounding': s02['a']['n_E_und'],
        'audit_R_undecidable_missing_weight': s02['a']['n_R_und_missing'],
        'our_kind2_ett': s02['a']['n_k2_ett'],
        'E_set_equals_ours': s02['a']['E_und_equals_ours'],
        'R_extra': s02['a']['R_und_minus_ours'], 'ours_not_in_R': s02['a']['ours_minus_R_und'],
        'ids_29': s02['a']['our_k2_ett'],
        'all_nonsense_stories': s02['a']['E_und_by_story_kind'],
        'E_undecidable_all_38': s02['a']['all_E_undecidable_by_reason_type'],
        'q27019': {'audit_E_range': [-0.58, -0.01], 'audit_R_range': [-0.59, 0.0], 'key': 'yes',
                   'drawn_world_stratum_differences': s03['27019']['stratum_differences_exact'],
                   'cladder_rule_on_each': s03['27019']['stratum_answers_cladder_rule'],
                   'our_kind2_range_any_weight': [-0.5837422564258741, -0.008703689369497614]},
        'audit_E_range_vs_our_any_value_range_max_diff': s02['a']['E_range_vs_our_anyvalue_range']['max_abs_diff']},
    'b_marginal': {
        'audit_marginal_R_contradict': s02['b']['audit_marginal_R_contradict'],
        'our_impossible_keys': s02['b']['our_impossible_keys'], 'same_questions': s02['b']['equal'],
        'audit_on_our_23_marginal_key_errors': s02['b']['audit_verdicts_on_our_23_marginal_key_errors'],
        'our_14_within_rounding_all_audit_band': s05['k1_marginal_within_rounding_R'],
        'audit_marginal_E_contradict_not_our_key_errors': s02['b']['audit_marginal_E_contradict_not_k1']},
    'c_nde_nie': {
        'R_contradict_13': s02['c']['R_contradict'],
        'R_contradict_place': {
            'key error and missing information': [23283, 25888], 'missing information only': [2857, 2892, 14744],
            'key error only': [], 'neither, arrowhead': [2318, 2569, 14708, 19446],
            'neither, in our rounding list (frontdoor)': [22284],
            'neither, CLadder rule fixes the key on the whole rounding box': [23576, 27536, 27554]},
        'R_contradict_under_cladder_rule_on_audit_range': {
            'contradict': [2892, 14708, 14744, 23283, 25888], 'undecidable': [2318, 2569, 2857, 19446, 22284],
            'agree': [23576, 27536, 27554]},
        'engine_key_right_exact_recipe': '11 of 13 (wrong: 23283, 25888)',
        'engine_key_right_textbook': '10 of 13 (wrong: 2569, 23283, 25888)',
        'band_63': s05['c_band_groups'],
        'band_arrowhead_neither_14_key_right_exact_recipe': s05['c_band_arrowhead_none_key_right'],
        'band_arrowhead_neither_with_pair_under_some_reading': s05['c_band_arrowhead_none_pair_any_reading'],
        'audit_on_our_37_go_between_missing_information': s02['c']['our_k2_go_between_audit_verdicts'],
        'audit_on_our_14_go_between_key_errors': s02['c']['our_k1_go_between_audit_verdicts'],
        'all_316_arrowhead_nde_nie': s05['arrowhead_nn_by_place_and_R']},
    'd_ett_contradictions': {str(i): eng(i) for i in (23669, 25363, 27535, 28887)},
    'c_engine_detail': {str(i): eng(i) for i in (2318, 2569, 2857, 2892, 14708, 14744, 19446, 22284, 23283, 23576, 25888, 27536, 27554)},
    'e_rounding': {
        'audit_band_rows': s02['e']['n_band'], 'audit_denominator_may_vanish': [8229],
        'audit_band_by_type_incl_8229': s05['band_by_type_with_dmv'],
        'our_340_by_audit_verdict': s05['k3_by_audit_R_reason'],
        'our_340_by_cut_role_and_audit': s05['k3_by_cut_role_and_audit'],
        'our_274_recovered_by_audit_verdict': s05['k3_recovered_by_audit_R'],
        'shared': s02['e']['n_both'], 'ours_only': s02['e']['n_ours_only'], 'audit_only_of_492': s02['e']['n_audit_only'],
        'ours_only_zero_denominator': [24741, 25078, 27635],
        'ours_only_one_side_of_zero_audit_agree': sorted(x['id'] for x in s02['e']['ours_only'] if x['audit_R'] == 'agree'),
        'ours_only_one_side_of_zero_audit_contradict': sorted(x['id'] for x in s02['e']['ours_only'] if x['audit_R'] == 'contradict'),
        'audit_only_reasons': {
            'answer rule only (not undecidable under CLadder rule on the audit range)': {
                'total': s06['band_not_cladder_und_n'], 'range only touches the line': s06['band_not_cladder_und_touching_line_only'],
                '0.005 rule removes the second answer': s06['band_not_cladder_und_true_0005']},
            'still undecidable under CLadder rule': {
                'ATE on IV, no formula under the exact reading': 12,
                'arrowhead NDE/NIE (formula is not the quantity asked)': 9,
                'marginal on a graph with loops, no formula under CLadder computation': 43,
                'of which our key errors': 14,
                'no pair found within the generator ranges (correlation 32, exp_away 9)': 41}},
        'cladder_rule_on_audit_ranges': {'undecidable': s04['cladder_rule_undecidable_n'],
                                         'of_our_340': s04['340_in_cladder_und'],
                                         'our_340_not_among_them': s04['340_not_in_cladder_und'],
                                         'not_in_our_340_why': s04['cladder_und_not_in_340_why']},
        'range_comparison_shared_319': s04['shared'],
        'range_comparison_all_questions': s02['e']['all_range_diff_by_type'],
        'correlation_box_constraint': s04['correlation'],
        'no_explicit_exclusion': {'k1_in_340': s02['e']['k1_in_340'], 'k2_in_340': s02['e']['k2_in_340'],
                                  'k1_certified_exact_reading': s02['e']['k1_in_c3_cert_exact'],
                                  'k1_certified_cladder_computation': s02['e']['k1_in_c3_cert_gen']}},
    'f_our_lists': {
        'k2_66_by_type_and_audit': s02['f']['k2_by_type_verdict'],
        'k2_62_recovered_by_type_and_audit': s02['f']['k2_recovered_by_type_verdict'],
        'k2_62_R': s02['f']['k2_recovered_R'], 'k2_62_E': s02['f']['k2_recovered_E'],
        'k2_go_between_ids_by_R': s05['k2_go_ids_by_R'], 'k2_go_between_recovered_ids_by_R': s05['k2_go_recovered_ids_by_R'],
        'k1_38_by_type_and_audit': s02['f']['k1_by_type_verdict'], 'k1_R': s02['f']['k1_R'], 'k1_E': s02['f']['k1_E'],
        'k1_ids_by_R': s05['k1_ids_by_R'], 'k1_not_recovered': s02['f']['k1_not_recovered'],
        'k1_ett_arrowhead_26793': s04['k1_ett']['26793']},
}
(H / 'cross-report.json').write_text(json.dumps(rep, indent=1, default=str), encoding='utf-8')
print('written', len(json.dumps(rep)))
