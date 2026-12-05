"""Bounded exact heterogeneous host packing. All scenario data is synthetic."""
import math


def integer(value, name, low, high):
    if type(value) is not int or not low <= value <= high:
        raise ValueError(f'{name} must be an integer in [{low}, {high}]')
    return value


def solve(data):
    if not isinstance(data, dict):
        raise ValueError('Expected a scenario object')
    resources = data.get('resources')
    if not isinstance(resources, list) or not 1 <= len(resources) <= 5 or any(not isinstance(r, str) or not r or len(r) > 32 for r in resources) or len(set(resources)) != len(resources):
        raise ValueError('resources must contain 1..5 unique names')
    hosts, jobs = data.get('hosts'), data.get('jobs')
    if not isinstance(hosts, list) or not 1 <= len(hosts) <= 12 or not isinstance(jobs, list) or not 1 <= len(jobs) <= 18:
        raise ValueError('Use 1..12 hosts and 1..18 jobs')
    limit = integer(data.get('node_limit', 100000), 'node_limit', 1, 300000)
    for rows, vector in ((hosts, 'capacity'), (jobs, 'demand')):
        seen = set()
        for row in rows:
            if not isinstance(row, dict) or not isinstance(row.get('id'), str) or not row['id'] or len(row['id']) > 64 or row['id'] in seen:
                raise ValueError('Every host/job needs a unique nonempty id within its list')
            seen.add(row['id'])
            if not isinstance(row.get(vector), dict) or set(row[vector]) != set(resources):
                raise ValueError(f'{row["id"]}: {vector} must specify every resource exactly')
            for r in resources:
                integer(row[vector][r], f'{row["id"]}.{r}', 0 if vector == 'demand' else 1, 1000000)
            if vector == 'demand' and not any(row[vector].values()):
                raise ValueError('A job must request at least one resource')
    host_ids = {h['id'] for h in hosts}
    for h in hosts:
        integer(h.get('cost_cents'), 'cost_cents', 1, 1000000)
    for j in jobs:
        if 'allowed_hosts' in j and (not isinstance(j['allowed_hosts'], list) or not j['allowed_hosts'] or any(not isinstance(x, str) or x not in host_ids for x in j['allowed_hosts']) or len(set(j['allowed_hosts'])) != len(j['allowed_hosts'])):
            raise ValueError(f'{j["id"]}: allowed_hosts must contain known distinct host ids')
        if not isinstance(j.get('separation', ''), str) or len(j.get('separation', '')) > 64:
            raise ValueError('separation must be a string, at most 64 characters')
    candidates = {j['id']: [i for i, h in enumerate(hosts) if h['id'] in j.get('allowed_hosts', host_ids) and all(j['demand'][r] <= h['capacity'][r] for r in resources)] for j in jobs}
    impossible = [j['id'] for j in jobs if not candidates[j['id']]]
    ordered = sorted(jobs, key=lambda j: (len(candidates[j['id']]), -sum(j['demand'][r] / max(h['capacity'][r] for h in hosts) for r in resources), j['id']))
    used = [{r: 0 for r in resources} for _ in hosts]
    placed = [[] for _ in hosts]
    groups = [set() for _ in hosts]
    current = {}
    best, best_score = None, (math.inf, math.inf)
    nodes, exhausted = 0, False

    def fits(j, i):
        return (not j.get('separation') or j['separation'] not in groups[i]) and all(used[i][r] + j['demand'][r] <= hosts[i]['capacity'][r] for r in resources)

    def put(j, i, add):
        for r in resources:
            used[i][r] += add * j['demand'][r]
        if add == 1:
            placed[i].append(j['id'])
            current[j['id']] = i
            if j.get('separation'):
                groups[i].add(j['separation'])
        else:
            placed[i].pop()
            del current[j['id']]
            if j.get('separation'):
                groups[i].remove(j['separation'])

    def visit(depth, cost, count):
        nonlocal nodes, exhausted, best, best_score
        if nodes >= limit:
            exhausted = True
            return
        nodes += 1
        if (cost, count) > best_score:
            return
        if depth == len(ordered):
            if (cost, count) < best_score:
                best_score, best = (cost, count), dict(current)
            return
        # Remaining aggregate capacity is a safe infeasibility bound.
        if any(sum(j['demand'][r] for j in ordered[depth:]) > sum(h['capacity'][r] - used[i][r] for i, h in enumerate(hosts)) for r in resources):
            return
        j = ordered[depth]
        for i in sorted(candidates[j['id']], key=lambda i: (0 if placed[i] else hosts[i]['cost_cents'], hosts[i]['id'])):
            if fits(j, i):
                opening = not placed[i]
                put(j, i, 1)
                visit(depth + 1, cost + (hosts[i]['cost_cents'] if opening else 0), count + int(opening))
                put(j, i, -1)
                if exhausted:
                    return

    if not impossible:
        visit(0, 0, 0)
    status = ('feasible_limit' if exhausted else 'optimal') if best is not None else ('unknown_limit' if exhausted else 'infeasible')
    output_hosts = []
    for i, h in enumerate(hosts):
        assigned = sorted(j['id'] for j in jobs if best is not None and best[j['id']] == i)
        usage = {r: sum(j['demand'][r] for j in jobs if j['id'] in assigned) for r in resources}
        output_hosts.append({**h, 'jobs': assigned, 'used': usage, 'free': {r: h['capacity'][r] - usage[r] for r in resources}})
    return {'status': status, 'nodes': nodes, 'node_limit': limit, 'proven': not exhausted,
            'cost_cents': best_score[0] if best is not None else None,
            'active_hosts': best_score[1] if best is not None else None,
            'assignment': {j: hosts[i]['id'] for j, i in sorted((best or {}).items())}, 'hosts': output_hosts,
            'resources': resources, 'jobs': jobs,
            'explanation': ('Jobs with no eligible host: ' + ', '.join(impossible)) if impossible else {
                'optimal': 'Search completed. This placement minimizes activated-host cost, then host count.',
                'feasible_limit': 'Node limit reached. Placement is feasible; optimality is not established.',
                'infeasible': 'Search completed without a placement satisfying every constraint.',
                'unknown_limit': 'Node limit reached without a complete placement. Feasibility remains unknown.'}[status],
            'candidates': {j: [hosts[i]['id'] for i in ids] for j, ids in candidates.items()}}
