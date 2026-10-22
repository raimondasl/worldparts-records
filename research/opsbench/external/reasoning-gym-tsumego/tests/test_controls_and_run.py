"""Tests of the controls, the samples, the run's guards and the independent verifier's
agreement with the checker. Development seeds only."""
from __future__ import annotations

import importlib.util
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))

import controls  # noqa: E402
import rg_pinned  # noqa: E402
import run_audit  # noqa: E402
import samples  # noqa: E402
import tsumego_audit as ta  # noqa: E402

RG = None
VER = None


def setUpModule():
    global RG, VER
    RG = rg_pinned.load()
    spec = importlib.util.spec_from_file_location('verify_independent', HERE / 'verify' / 'verify_independent.py')
    VER = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(VER)


class TestSamples(unittest.TestCase):
    def test_disjoint(self):
        samples.check_disjoint()
        dev = set()
        for e in samples.plan('dev')['tsumego'] + samples.plan('dev')['negative_controls']:
            dev.update(samples.rng_seeds(e))
        self.assertFalse(any(samples.is_confirmatory_rng_seed(s) for s in dev))

    def test_overlap_is_refused(self):
        saved = list(samples.DEV)
        try:
            samples.DEV.append(('tsumego', 'easy', 90, 10))
            with self.assertRaises(RuntimeError):
                samples.check_disjoint()
        finally:
            samples.DEV[:] = saved

    def test_generate_refuses_confirmatory_seed_in_dev(self):
        # seed 45 is the first published RNG seed: refused before any item is drawn
        with self.assertRaises(RuntimeError):
            run_audit.generate(RG, ('tsumego', 'easy', samples.PUBLISHED_SEED, 3), 'dev')

    def test_confirm_needs_the_flag(self):
        # stops at argument parsing, before anything is loaded or generated
        with self.assertRaises(SystemExit):
            run_audit.main(['--phase', 'confirm', '--out', 'unused'])

    def test_settings_match_the_verifier_copy(self):
        self.assertEqual({f'{g}/{s}': v for (g, s), v in samples.SETTINGS.items()}, VER.SETTINGS)


class TestFreeze(unittest.TestCase):
    def test_freeze_text(self):
        ids = run_audit.script_ids()
        text = ''.join(f'100644 blob {oid}\t{p}\n' for p, oid in ids.items())
        self.assertTrue(run_audit.check_freeze(text)['ok'])
        bad = text.replace(ids['tsumego_audit.py'], '0' * 40)
        self.assertFalse(run_audit.check_freeze(bad)['ok'])
        fewer = ''.join(f'100644 blob {oid}\t{p}\n' for p, oid in ids.items() if p != 'controls.py')
        self.assertFalse(run_audit.check_freeze(fewer)['ok'])


class TestNegativeControls(unittest.TestCase):
    def test_dev_items_have_no_certificate(self):
        for gen, setting in (('mini_sudoku', 'easy'), ('mini_sudoku', 'hard'), ('sudoku', 'easy')):
            ds = RG.create_dataset(gen, seed=samples.DEV_SEED, size=5, **samples.SETTINGS[(gen, setting)])
            for i in range(5):
                r = controls.check_sudoku_entry(gen, ds, ds[i])
                self.assertFalse(r['certificate'])
                self.assertTrue(r['key_full_credit'] and r['puzzle_equals_metadata'])

    def test_two_solutions_and_a_wrong_key_are_flagged(self):
        ds = RG.create_dataset('mini_sudoku', seed=samples.DEV_SEED, size=1)
        e = ds[0]
        sol = e['metadata']['solution']
        # an empty grid has many solutions: class A
        blank = '\n'.join(' '.join('_' for _ in range(4)) for _ in range(4))
        q = e['question'].replace(ds._board_to_string(e['metadata']['puzzle']), blank)
        r = controls.check_sudoku_entry('mini_sudoku', ds, {**e, 'question': q})
        self.assertTrue(r['certificate_A'])
        # a key with two cells swapped breaks the rules: class B
        bad = [row[:] for row in sol]
        bad[0][0], bad[0][1] = bad[0][1], bad[0][0]
        r = controls.check_sudoku_entry('mini_sudoku', ds, {**e, 'answer': ds._board_to_string(bad)})
        self.assertTrue(r['certificate_B'])

    def test_solvers_agree(self):
        ds = RG.create_dataset('sudoku', seed=samples.DEV_SEED, size=3)
        for i in range(3):
            p = ds[i]['metadata']['puzzle']
            self.assertEqual(controls.count_solutions(p, 9, 3, 3), 1)
            self.assertEqual(VER.solve_count(p, 9, 3), 1)
            # keep only the first row: many solutions, so both must stop at 2
            q = [p[0][:]] + [[0] * 9 for _ in range(8)]
            self.assertEqual(controls.count_solutions(q, 9, 3, 3), 2)
            self.assertEqual(VER.solve_count(q, 9, 3), 2)


class TestPositiveControls(unittest.TestCase):
    def test_scripted_items(self):
        pc = controls.positive_controls(RG)
        self.assertTrue(pc['passed'])
        p1 = pc['items']['P1_fault_fires']
        self.assertEqual((p1['type'], p1['sub'], p1['key'], p1['key_captures']), ('T1', 'none', 'F5', 0))
        self.assertEqual(p1['key_adjacent_white_liberties_after'], 3)  # D7, E8 and F7
        p0 = pc['items']['P0_clean']
        self.assertEqual((p0['type'], p0['key_captures']), ('none', 4))

    def test_script_must_be_used_up(self):
        probe = RG.create_dataset('tsumego', seed=0, size=1)
        script = controls._scripts(probe._prompt_templates)['P0_clean'] + [('random', 0.5)]
        with self.assertRaises(RuntimeError):
            controls.scripted_item(RG, script)


class TestMechanism(unittest.TestCase):
    def test_recording_stream_equals_random(self):
        import mechanism
        from random import Random
        a, b = Random(samples.DEV_SEED), mechanism.RecordingRandom(samples.DEV_SEED)
        for _ in range(200):
            self.assertEqual(a.randint(0, 18), b.randint(0, 18))
            self.assertEqual(a.random(), b.random())
            self.assertEqual(a.choice(['plus', 'L', 'T']), b.choice(['plus', 'L', 'T']))

    def test_replay_finds_the_formation(self):
        import mechanism
        seen_t1 = 0
        for setting in ('easy', 'hard'):
            params = samples.SETTINGS[('tsumego', setting)]
            ds = RG.create_dataset('tsumego', seed=samples.DEV_SEED, size=40, **params)
            cert = RG.create_dataset('tsumego', seed=0, size=1, **params)
            for i in range(40):
                try:
                    e = ds[i]
                except RuntimeError:
                    ds = RG.create_dataset('tsumego', seed=samples.DEV_SEED, size=40, **params)
                    continue
                m = mechanism.explain(RG, params, samples.DEV_SEED, i, e)
                self.assertTrue(m['replayed'] and m['forced_is_key'])
                if ta.certify_entry(cert, e, cert.config.max_stones)['type'] == 'T1':
                    seen_t1 += 1
                    self.assertTrue(m['merged'])
                    self.assertGreaterEqual(m['group_liberties'], 2)
        self.assertGreater(seen_t1, 0)


class TestVerifierAgrees(unittest.TestCase):
    def test_dev_slice(self):
        for setting in ('easy', 'hard'):
            params = samples.SETTINGS[('tsumego', setting)]
            ds = RG.create_dataset('tsumego', seed=samples.DEV_SEED, size=40, **params)
            cert = RG.create_dataset('tsumego', seed=0, size=1, **params)
            for i in range(40):
                e = ds[i]
                rec = ta.certify_entry(cert, e, cert.config.max_stones)
                mine = VER.recheck_tsumego(e['question'], e['answer'], cert.config.max_stones)
                self.assertEqual(VER.compare_tsumego(rec, mine), [], f'{setting} {i}')

    def test_tampering_is_seen(self):
        ds = RG.create_dataset('tsumego', seed=samples.DEV_SEED, size=1)
        e = ds[0]
        rec = ta.certify_entry(RG.create_dataset('tsumego', seed=0, size=1), e, 15)
        mine = VER.recheck_tsumego(e['question'], e['answer'], 15)
        self.assertNotEqual(VER.compare_tsumego({**rec, 'type': 'T1'}, mine), [])
        self.assertNotEqual(VER.compare_tsumego({**rec, 'key_captures': 99}, mine), [])

    def test_intervals_agree(self):
        for k, n in ((0, 100), (7, 100), (150, 1000), (300, 2000), (1000, 1000)):
            a, b = ta.clopper_pearson(k, n), VER.exact_ci(k, n)
            self.assertAlmostEqual(a[0], b[0], places=7)
            self.assertAlmostEqual(a[1], b[1], places=7)


if __name__ == '__main__':
    unittest.main()
