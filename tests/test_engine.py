import copy
import itertools
import json
import random
import unittest
from pathlib import Path
from engine import solve

DEFAULT = json.loads((Path(__file__).parents[1] / 'presets.json').read_text())[0]['scenario']


def oracle(data):
    """Independent exhaustive assignment oracle; no solver helpers or pruning."""
    best = None
    for assignment in itertools.product(range(len(data['hosts'])), repeat=len(data['jobs'])):
        valid = True
        for i, h in enumerate(data['hosts']):
            jobs = [j for k, j in enumerate(data['jobs']) if assignment[k] == i]
            if any(sum(j['demand'][r] for j in jobs) > h['capacity'][r] for r in data['resources']):
                valid = False
            if any(h['id'] not in j.get('allowed_hosts', [h['id']]) for j in jobs):
                valid = False
            labels = [j['separation'] for j in jobs if j.get('separation')]
            if len(labels) != len(set(labels)):
                valid = False
        if valid:
            active = set(assignment)
            score = (sum(data['hosts'][i]['cost_cents'] for i in active), len(active))
            best = min(best, score) if best else score
    return best


class PackingTests(unittest.TestCase):
    def test_preset_and_determinism(self):
        result = solve(DEFAULT)
        self.assertEqual(result, solve(DEFAULT))
        self.assertEqual((result['cost_cents'], result['active_hosts']), oracle(DEFAULT))
        self.assertEqual(result['status'], 'optimal')

    def test_random_small_cases_against_independent_oracle(self):
        rng = random.Random(381)
        for _ in range(60):
            data = {'resources': ['a', 'b'], 'hosts': [{'id': str(i), 'capacity': {'a': rng.randint(2, 7), 'b': rng.randint(2, 7)}, 'cost_cents': rng.randint(1, 5)} for i in range(3)], 'jobs': []}
            for i in range(rng.randint(1, 5)):
                j = {'id': 'j'+str(i), 'demand': {'a': rng.randint(1, 4), 'b': rng.randint(1, 4)}, 'separation': rng.choice(['', 'x', 'y'])}
                if rng.random() < .4:
                    j['allowed_hosts'] = [rng.choice(['0', '1', '2'])]
                data['jobs'].append(j)
            expected = oracle(data)
            result = solve(data)
            self.assertEqual(result['status'], 'optimal' if expected else 'infeasible')
            if expected:
                self.assertEqual((result['cost_cents'], result['active_hosts']), expected)

    def test_resource_conservation(self):
        result = solve(DEFAULT)
        self.assertEqual(len(result['assignment']), len(DEFAULT['jobs']))
        for r in DEFAULT['resources']:
            self.assertEqual(sum(h['used'][r] for h in result['hosts']), sum(j['demand'][r] for j in DEFAULT['jobs']))
            for h in result['hosts']:
                self.assertGreaterEqual(h['free'][r], 0)
                self.assertEqual(h['used'][r] + h['free'][r], h['capacity'][r])

    def test_separation_can_make_capacity_infeasible(self):
        d = {'resources':['r'], 'hosts':[{'id':'h','cost_cents':1,'capacity':{'r':10}}], 'jobs':[{'id':str(i),'demand':{'r':1},'separation':'g'} for i in range(2)]}
        self.assertEqual(solve(d)['status'], 'infeasible')

    def test_limit_does_not_claim_infeasible(self):
        d = copy.deepcopy(DEFAULT); d['node_limit'] = 1
        self.assertEqual(solve(d)['status'], 'unknown_limit')
        self.assertFalse(solve(d)['proven'])

    def test_feasible_limit(self):
        d = {'resources':['r'],'hosts':[{'id':str(i),'cost_cents':1,'capacity':{'r':10}} for i in range(2)],'jobs':[{'id':'j','demand':{'r':1}}],'node_limit':2}
        r = solve(d)
        self.assertEqual(r['status'], 'feasible_limit')
        self.assertEqual(len(r['assignment']), 1)

    def test_missing_host_and_invalid_numbers_rejected(self):
        for mutate in [lambda d: d['jobs'][0].update(allowed_hosts=['absent']), lambda d: d['hosts'][0].update(cost_cents=True), lambda d: d['jobs'][0]['demand'].update(cpu=-1), lambda d: d['resources'].append('cpu')]:
            d = copy.deepcopy(DEFAULT); mutate(d)
            with self.assertRaises(ValueError): solve(d)

    def test_no_candidates_proven_without_search(self):
        d = copy.deepcopy(DEFAULT); d['jobs'][0]['demand']['cpu'] = 999999
        r = solve(d)
        self.assertEqual(r['status'], 'infeasible')
        self.assertIn('render', r['explanation'])
        self.assertEqual(r['nodes'], 0)

    def test_input_not_mutated(self):
        before = copy.deepcopy(DEFAULT); solve(DEFAULT)
        self.assertEqual(before, DEFAULT)


if __name__ == '__main__': unittest.main()
