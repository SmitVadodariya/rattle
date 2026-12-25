# K46: signed native fault contract audit and independent x86-64 replay

**Decision:** All four native/compiler-interpreter fault comparisons still **fail**. Their failure is **outside the specified native execution theorem**, not a demonstrated bug in that theorem. Do not use the unproved native executable as the fault oracle or alter the upstream compiler, expected exits, or source-rejection gates on this evidence.

## What the specification actually quantifies over

1. [`IsBuiltFrom`, lines 78–88](https://github.com/SmitVadodariya/rattle/blob/3237c1496bb7566637d2bacf51c67d8c984d4e56/rattle/compiler/backend/codegen/specs/Program.antt#L78-L88) has two distinct obligations. `meets` takes a whole-program `IsVerified` proof before promising `MeetsClaim`; `is_compiled` takes closed linked MIR. Closure by itself does **not** promise trace equivalence, because the resulting execution theorem has another premise below. The verified compiler CLI's [`Compiles` record](https://github.com/SmitVadodariya/rattle/blob/3237c1496bb7566637d2bacf51c67d8c984d4e56/rattle/compiler/cli/verified/specs/Compiling.antt#L41-L52) has this latter conditional field; the CLI's [`Exits`](https://github.com/SmitVadodariya/rattle/blob/3237c1496bb7566637d2bacf51c67d8c984d4e56/rattle/compiler/cli/verified/specs/Lib.antt#L19-L24) says what a successful compiler process claims, not what a faulty input program must print.
2. [`IsCompiledFrom` → `IsExecutableOf.runs`, lines 354–384](https://github.com/SmitVadodariya/rattle/blob/3237c1496bb7566637d2bacf51c67d8c984d4e56/rattle/compiler/backend/refinement/linux/specs/Executable.antt#L354-L384) explicitly requires `IsSafe (launched launch locals_size source)`, as well as a suitable host and start, before giving `RunsAs`. This is about a given launch and all reachable runs at that launch. Loading and non-writable-code properties are separate fields; it is the **execution/behavior** conclusion, not every field, that we decline to apply here.
3. [`IsSafe`, lines 168–173](https://github.com/SmitVadodariya/rattle/blob/3237c1496bb7566637d2bacf51c67d8c984d4e56/rattle/compiler/backend/refinement/behavior/src/Behavior.antt#L168-L173) quantifies over reachable halted outcomes and requires each has a `Shows` witness. [Its constructors, lines 89–103](https://github.com/SmitVadodariya/rattle/blob/3237c1496bb7566637d2bacf51c67d8c984d4e56/rattle/compiler/backend/refinement/behavior/src/Behavior.antt#L89-L103) have no fault case; a defined abort is different. The [MIR semantics, lines 10–13, 53](https://github.com/SmitVadodariya/rattle/blob/3237c1496bb7566637d2bacf51c67d8c984d4e56/rattle/logic/semantics/README.md#L10-L13) and [integer rules](https://github.com/SmitVadodariya/rattle/blob/3237c1496bb7566637d2bacf51c67d8c984d4e56/rattle/logic/semantics/README.md#L53) explicitly classify loss of value on an exact integer cast and strict overflow as undefined MIR faults, not defined resource aborts. The [bootstrap recheck specification summary, lines 50–56](https://github.com/SmitVadodariya/rattle/blob/3237c1496bb7566637d2bacf51c67d8c984d4e56/rattle/bootstrap/recheck/README.md#L50-L56) also explicitly excludes faulting input MIR. Applicability is not a matter of whether the diagnostic text happens to match a native exit.
4. Separately, the published [build-mode contract, lines 40–46](https://github.com/SmitVadodariya/rattle/blob/3237c1496bb7566637d2bacf51c67d8c984d4e56/rattle/README.md#L40-L46) and [threat model, line 17](https://github.com/SmitVadodariya/rattle/blob/3237c1496bb7566637d2bacf51c67d8c984d4e56/rattle/docs/THREAT_MODEL.md#L15-L17) expressly withhold program guarantees for unproved builds. A typed export, a normal link, and a successful valid-input run are not a per-program safety proof.

## Independent replay

On a second Linux x86-64 environment, each pinned ELF was executed with a five-second timeout, no input, and separate output streams. CRCs and all 173 manifest members in the 175-member source ZIP were checked. Native returns were re-executed here, not copied from the archived expected fields. The interpreter data below are the original archived observations; we did not rerun the interpreter, the full compiler proof or a per-program verifier. No changes were made to the seven programs. Exact input source, MIR, executable, and original raw streams are in the [pinned original ZIP and run](https://github.com/SmitVadodariya/rattle/blob/716c7f5d571f9f81dc78665bd2dbccbce24d10f9/universal/research/k46/evidence/README.md).

| Whole program | Fault-free control or failing operation | Archived interpreter | Fresh native process |
|---|---|---|---|
| exact / swapped / wrong_high | three distinct nonfaulting witnesses | returned 42 / 4 / 5 | 42 / 4 / 5 |
| narrow_pos / narrow_neg | exact `i16 → i8` on 128 / −129 | LossyCast / LossyCast | 43 / 43 |
| overflow_pos | 16,384 × 2 = 32,768 before subtraction, outside signed 16-bit range | Overflow | 43 |
| overflow_neg | −10,923 × 3 = −32,769 before addition, outside signed 16-bit range | Overflow | 43 |

All seven fresh native stderr/stdout streams were empty. Native 43 is the caller's ordinary nonzero-result branch; it is not a trap. The original failing receipt [remains available](https://github.com/SmitVadodariya/rattle/blob/e49077aebd432438126222318f1343afaf7e3a76/universal/research/k46/evidence/FAILED-RUN.md). The [Wasm experiment](https://github.com/SmitVadodariya/rattle/blob/162684cb9b1a976f9adc2b0c4a3ec1f3b0e60b11/universal/research/k47/evidence/README.md) chose to trap these four fault packets; this is a separately tested, stronger policy, not an obligation retroactively imposed on native x86.

## Disposition and next gates

Keep both the **negative native parity result** and the **out-of-domain theorem label**. Control agreement is bounded evidence, not proof of `IsSafe` for all calls or of the compiler. If a runtime-independent behavior is required for out-of-range caller inputs, give a new helper an explicit source-level checked result and a stated error contract; drive the *same defined* boundary cases through interpreter and native before expecting equality. For a formal positive claim on the existing helper, independently establish a sufficient input domain on the linked and called path and verify the per-program verdict. Do not promote it if a verifier failed, timed out, or merely compiled without proofs. Neither is a reason to weaken the current negatives.

### Fresh machine-readable output

```json
{
  "archive_sha256": "5922dd4d213d7d6b0d7d1f967145d78a9542dbb5848b7b276153517fa7298179",
  "manifest_entries": 173,
  "platform": "Linux x86_64",
  "native_replay": "fresh execution of pinned ELF",
  "interpreter": "archived only, not rerun",
  "cases": [
    {
      "name": "exact",
      "elf_sha256": "9de807d132487ba014e1c02e66e8b75381fcdfc2a1191f5bf5b6738634e66dcb",
      "mir_sha256": "56e34c232351dcf2cfd04be734bd60eb2340af09291c9ddfc8b140f07b9e6ac1",
      "source_status_archived": [
        "returned 42"
      ],
      "fresh_native_exit": 42,
      "fresh_stdout_hex": "",
      "fresh_stderr_hex": ""
    },
    {
      "name": "swapped",
      "elf_sha256": "7925b2518a0ee7f6de17064edaa437133d4cab710151c6357fee249db3f61e29",
      "mir_sha256": "da0425d0aea62cf239b924e554738beea6318aa040787ba1f42c2294c7d42bf1",
      "source_status_archived": [
        "returned 4"
      ],
      "fresh_native_exit": 4,
      "fresh_stdout_hex": "",
      "fresh_stderr_hex": ""
    },
    {
      "name": "wrong_high",
      "elf_sha256": "9175fdd6cea4e708ce6c26bca9dc5e668eff8278972df909876978dd59d30ff0",
      "mir_sha256": "61f05fe32ffa419bc14fbd9e037c6a7a14bce2d818a2a9908bbcf53b3f3b927c",
      "source_status_archived": [
        "returned 5"
      ],
      "fresh_native_exit": 5,
      "fresh_stdout_hex": "",
      "fresh_stderr_hex": ""
    },
    {
      "name": "narrow_pos",
      "elf_sha256": "d82e717bf8005adaa3392cdfd364c1de2789fa571af48e138265da2e5711e305",
      "mir_sha256": "ccfbae09c501185f2ab5ee46b298b7f7d4e2176c26ca393c1ea84b3a6dcd4a3b",
      "source_status_archived": [
        "faulted: LossyCast",
        "  thread 0, in signedlib::mix at [3, 1]: an assignment",
        "  thread 0, in listall::main at [1]: a call"
      ],
      "fresh_native_exit": 43,
      "fresh_stdout_hex": "",
      "fresh_stderr_hex": ""
    },
    {
      "name": "narrow_neg",
      "elf_sha256": "59a9b250fa6f8919cc267a7e45a767bbb739b989589cb7e05593282bc1cc7e2c",
      "mir_sha256": "bccde43e01aebf29740c4e9962e0371d361317017656154bdd4bbf3874ed317f",
      "source_status_archived": [
        "faulted: LossyCast",
        "  thread 0, in signedlib::mix at [3, 1]: an assignment",
        "  thread 0, in listall::main at [1]: a call"
      ],
      "fresh_native_exit": 43,
      "fresh_stdout_hex": "",
      "fresh_stderr_hex": ""
    },
    {
      "name": "overflow_pos",
      "elf_sha256": "be4613e888544d8b49eaf31a5f0e6a154595220468ab749e5799ad1f5c890d3e",
      "mir_sha256": "9b68617fa846cd1400107b51508c8154b522d6bde38071c32051ec6f9a9bec57",
      "source_status_archived": [
        "faulted: Overflow",
        "  thread 0, in signedlib::mix at [5, 2]: an assignment",
        "  thread 0, in listall::main at [1]: a call"
      ],
      "fresh_native_exit": 43,
      "fresh_stdout_hex": "",
      "fresh_stderr_hex": ""
    },
    {
      "name": "overflow_neg",
      "elf_sha256": "b6a47747d0b7ee8228e402409f09f9198dcd9b58b8218ee46b2ea7c0e8493801",
      "mir_sha256": "85084e6e9c6aa6f8bc8ccb9769a5324123e6d69fed4b53a9d7b25ec97f665b22",
      "source_status_archived": [
        "faulted: Overflow",
        "  thread 0, in signedlib::mix at [5, 2]: an assignment",
        "  thread 0, in listall::main at [1]: a call"
      ],
      "fresh_native_exit": 43,
      "fresh_stdout_hex": "",
      "fresh_stderr_hex": ""
    }
  ]
}
```

### Reproduce from the original pinned receipt

On a trusted x86-64 Linux test host, save the block below as `replay.py`, fetch `native.zip` from the pinned K46 evidence commit, and use a new empty pathname `./test-elfs` that does not already exist. Run the binaries in an isolated environment. First run `python3 replay.py prepare native.zip ./test-elfs` to validate and unpack only the seven named ELF files. Then run `python3 replay.py run native.zip ./test-elfs`. This reproduces native observation only; it never claims verifier acceptance.

```python
#!/usr/bin/env python3
"""Run pinned K46 native artifacts only, replay archived interpreter observations, do not invoke proof checker."""
import hashlib, json, os, platform, subprocess, sys, zipfile
from pathlib import Path
from tempfile import TemporaryDirectory

ARCHIVE = '5922dd4d213d7d6b0d7d1f967145d78a9542dbb5848b7b276153517fa7298179'
spec = {'exact': (42, 'returned 42'), 'swapped': (4, 'returned 4'), 'wrong_high': (5, 'returned 5'), 'narrow_pos': (43, 'faulted: LossyCast'), 'narrow_neg': (43, 'faulted: LossyCast'), 'overflow_pos': (43, 'faulted: Overflow'), 'overflow_neg': (43, 'faulted: Overflow')}
def h(b): return hashlib.sha256(b).hexdigest()
def check(cond, msg):
    if not cond: raise ValueError(msg)
def main():
    mode, archive, root = sys.argv[1:]
    root = Path(root).resolve()
    check(mode in ['prepare','run'], 'unknown mode')
    check(h(Path(archive).read_bytes()) == ARCHIVE, 'archive digest')
    receipts = []
    with zipfile.ZipFile(archive) as z:
        names = z.namelist()
        check(len(set(names)) == len(names) == 175 and z.testzip() is None, 'archive structure')
        idx = dict(row.split('  ', 1)[::-1] for row in z.read('SHA256SUMS').decode().splitlines())
        check(len(idx) == 173, 'manifest size')
        check(all(h(z.read(k)) == v for k,v in idx.items()), 'member digest')
        if mode == 'prepare':
            root.mkdir(mode=0o700, exist_ok=False)
        else:
            check(platform.machine() == 'x86_64' and platform.system() == 'Linux', 'native platform')
        for name, (rc, source_status) in spec.items():
            f = root / (name + '.native.elf')
            member = z.read(f.name)
            check(member[:6] == b'\x7fELF\x02\x01' and int.from_bytes(member[18:20],'little') == 62, 'x86-64 ELF')
            if mode == 'prepare':
                with f.open('xb') as out: out.write(member)
                f.chmod(0o500)
                continue
            check(h(f.read_bytes()) == idx[f.name], 'prepared executable changed')
            p = subprocess.run([str(f)], stdin=subprocess.DEVNULL, capture_output=True, env={}, cwd=root, timeout=5)
            lines = z.read(name+'.interp.status').decode().strip().splitlines()
            check(lines[0] == source_status, name + ' source status')
            check(len(lines) == (3 if source_status.startswith('faulted') else 1), 'source frame count')
            check(p.returncode == rc == int(z.read(name+'.native.status')), 'native status')
            check(p.stdout == z.read(name+'.native.out') == b'' and p.stderr == z.read(name+'.native.err') == b'', 'native streams')
            receipts.append(dict(name=name,elf_sha256=idx[f.name],mir_sha256=idx[name+'.mir'],source_status_archived=lines, fresh_native_exit=p.returncode,fresh_stdout_hex=p.stdout.hex(),fresh_stderr_hex=p.stderr.hex()))
    if mode == 'run':
        print(json.dumps(dict(archive_sha256=ARCHIVE,manifest_entries=173,platform=platform.system()+' '+platform.machine(),native_replay='fresh execution of pinned ELF',interpreter='archived only, not rerun',cases=receipts),indent=2))
if __name__ == '__main__': main()
```
