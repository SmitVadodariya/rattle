"""Enumerate abstract C11 release-sequence relay executions, not hardware schedules."""
from itertools import product

def outcomes(release, acquire, rmw):
    # Reader observes flag=2 written by relay. Relay reads flag=1.
    # A relaxed RMW extends the writer's release sequence; a plain store does not.
    hb = release and acquire and rmw
    # Atomic payload starts at 0; writer stores 1 before publishing flag.
    # Write-read coherence excludes initial value if writer happens-before reader.
    return {1} if hb else {0, 1}

def main():
    for release, acquire, rmw in product((False, True), repeat=3):
        result = outcomes(release, acquire, rmw)
        assert (0 not in result) == (release and acquire and rmw)
        print(int(release), int(acquire), int(rmw), sorted(result))
    assert outcomes(True, True, True) == {1}
    for args in [(False, True, True), (True, False, True), (True, True, False)]:
        assert 0 in outcomes(*args)

if __name__ == "__main__":
    main()
