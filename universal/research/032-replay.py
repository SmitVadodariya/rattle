"""Offline check for the 031 trace. Run with a path to 031-results.json."""
import copy
import json
import sys
from pathlib import Path


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def check(data):
    w, n, batch = 4, 1024, 16
    for key, value in dict(workers=w, rounds=n, batch=batch, counter=w*n*batch).items():
        require(type(data[key]) is int and data[key] == value, key)
    traces = data['traces']
    require(len(traces) == w, 'worker count')
    require(len(data['winners']) == n, 'race count')
    for trace in traces:
        require(len(trace['observations']) == n and len(trace['tickets']) == n*batch, 'length')
        for field in ('observations', 'tickets'):
            require(all(type(x) is int for x in trace[field]), 'noninteger')
    for i, winner in enumerate(data['winners']):
        values = [t['observations'][i] for t in traces]
        require(values.count(0) == 1, 'winner count')
        owner = values.index(0) + 1
        require(type(winner) is int and winner == owner, 'winner mismatch')
        require(values.count(owner) == w-1, 'loser observation')
        # All workers must finish the previous batch before crossing the barrier.
        groups = [t['tickets'][i*batch:(i+1)*batch] for t in traces]
        require(all(g == sorted(g) for g in groups), 'worker order')
        require(sorted(sum(groups, [])) == list(range(i*w*batch, (i+1)*w*batch)), 'round interval')


def controls(data):
    def reject(bad, expected):
        try:
            check(bad)
        except ValueError as exc:
            require(str(exc) == expected, 'wrong rejection')
            return
        raise ValueError('accepted corruption')

    bad = copy.deepcopy(data)
    row = bad['traces'][0]['tickets']
    row[0], row[1] = row[1], row[0]
    reject(bad, 'worker order')

    # A synthetic valid ordering lets us swap across the first barrier
    # without breaking global uniqueness or any individual worker's order.
    bad = copy.deepcopy(data)
    rows = [t['tickets'] for t in bad['traces']]
    for t, row in enumerate(rows):
        row[:32] = [64*r + 16*t + j for r in range(2) for j in range(16)]
    check(bad)
    rows[3][15], rows[0][16] = rows[0][16], rows[3][15]
    reject(bad, 'round interval')

    bad = copy.deepcopy(data)
    bad['traces'][bad['winners'][0] % 4]['observations'][0] = 0
    reject(bad, 'winner count')


if __name__ == '__main__':
    data = json.loads(Path(sys.argv[1]).read_text())
    check(data)
    controls(data)
    print('031 replay passed, 1024 round intervals, 3 corruptions rejected')
