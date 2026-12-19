"""Check every legal vector length choice for the 036 strip-mining loop."""
import json



def audit(capacity):
    # At most one step per path can have a choice. Its remainder fits.
    paths = [1]
    skipped = 0
    for remaining in range(1, 1025):
        maximum = min(remaining, capacity)
        minimum = maximum
        if capacity < remaining < 2 * capacity:
            minimum = (remaining + 1) // 2
        choices = range(minimum, maximum + 1)
        paths.append(sum(paths[remaining - vl] for vl in choices))
        for vl in choices:
            # Correct progress leaves a contiguous suffix. A fixed stride
            # skips live lanes if hardware picks less than capacity here.
            if vl < capacity and remaining > vl:
                skipped += 1
        if paths[-1] < 1:
            raise ValueError(remaining)
    for length in range(1025):
        observed = 0
        pending = [(0, length)]
        while pending:
            start, left = pending.pop()
            if start + left != length:
                raise ValueError('gap or overlap')
            if not left:
                observed += 1
                continue
            for active in range(1, capacity + 1):
                if left <= capacity:
                    allowed = active == left
                elif left >= 2 * capacity:
                    allowed = active == capacity
                else:
                    allowed = 2 * active >= left
                if allowed:
                    pending.append((start + active, left - active))
        if observed != paths[length]:
            raise ValueError((length, observed))
    return dict(capacity=capacity, paths=sum(paths), unsafe_transitions=skipped)


if __name__ == '__main__':
    results = [audit(width) for width in (4, 8, 16)]
    for result in results:
        width = result['capacity']
        # Closed form for all non-maximal choices over one ambiguous interval.
        if result['unsafe_transitions'] != (width // 2) * (width // 2 - 1):
            raise ValueError(result)
    print(json.dumps(results))
