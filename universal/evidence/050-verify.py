"""Offline consistency check for selected CI output. Run from the repository root."""
import hashlib
import json
import zipfile
from pathlib import Path

data = json.loads(Path(__file__).with_name('050-results.json').read_text())

def require(ok, label):
    if not ok:
        raise ValueError(label)

def verify(record):
    digest = hashlib.sha256(Path('universal/memory/relay.c').read_bytes()).hexdigest()
    for host in ['aarch64', 'x86_64']:
        lines = record[host]
        require(lines[:3] == [record['relay_commit'], host, digest+'  universal/memory/relay.c'], host)
        require([s for s in lines[3:] if 'version' not in s and not s.startswith('gcc (')] ==
                [s for cc in ('gcc','clang') for opt in ('0','3')
                 for s in (cc+' -O'+opt, 'rounds=100000 stale=0')], host+' rounds')
    require(set(record['sources']) == set(["antt/kernels/judge/src/raw.rs","antt/crates/antt-values/src/raw.rs","antt/kernels/judge/src/raw/tests.rs",".github/workflows/independent-windows.yml",".github/workflows/independent-relay.yml"]), 'source list')
    # The allocator and Windows workflow have evolved since this run.
    archive = Path(__file__).with_name("050-sources.zip")
    require(hashlib.sha256(archive.read_bytes()).hexdigest() ==
            "9b3293575335b14531e15cfc0cf0c4e2422678004873443209f83985c76004e8", "source bundle")
    with zipfile.ZipFile(archive) as inputs:
        require(sorted(record["sources"]) == sorted(inputs.namelist()), "historical inputs")
        for name, digest in record['sources'].items():
            require(hashlib.sha256(inputs.read(name)).hexdigest() == digest, name)
    for os in ['linux','windows']:
        lines = record[os]
        require(not any(s.startswith('error') for s in lines), os+' error')
        tests = ['a_chunk_is_written_within_its_room_alone',
                 'cells_cut_a_place_to_their_number_and_are_released_to_zero',
                 'no_chunk_lies_past_the_last_word_and_any_place_may_be_read']
        if os == 'windows':
            tests.extend(['stable_growth_and_bounds','parallel_chunks_are_disjoint_across_growth'])
            require('verified 71344 files from '+record['allocator_commit'] in lines, 'snapshot')
        judge = ["words_read_as_written_and_any_place_is_mapped","chunks_lie_apart_and_end","a_draft_is_mended_taken_back_and_written_again","what_lies_before_the_mark_is_not_mended - should panic","threads_find_what_others_wrote","threads_give_back_beside_readers","a_window_reaches_past_the_last_cell","a_window_begins_in_its_room - should panic","what_is_released_is_zero_and_no_more","a_machine_outlives_all_other_holders_of_its_tables","words_grow_in_place_under_readers"]
        if os == 'windows':
            judge.remove('words_grow_in_place_under_readers')
        tests += judge
        require(sorted(s for s in lines if s.startswith('test raw::')) ==
                sorted('test raw::tests::'+t+' ... ok' for t in tests), os+' tests')
        results = [s for s in lines if s.startswith('test result:')]
        require(len(results) == 2, os+' reports')
        for report, count in zip(results, (len(tests)-len(judge),len(judge))):
            require(report.startswith(f'test result: ok. {count} passed; 0 failed; 0 ignored;'), os+' verdict')
        require(any('Checking antt-refiner' in s for s in lines)
                and any('Finished `dev` profile' in s for s in lines), os+' refiner')

verify(data)
for key, fragment in [('linux','test raw::'),('windows','verified '),('windows','Finished `dev`'),
                      ('aarch64','stale=0'),('x86_64','clang -O3')]:
    mutated = data[key].copy()
    i = next(i for i,s in enumerate(mutated) if fragment in s)
    mutated[i] = 'altered'
    try:
        verify({**data, key:mutated})
    except ValueError:
        continue
    raise ValueError('missed '+fragment)
print('Matched two native test reports, eight relay runs and five negative controls')
