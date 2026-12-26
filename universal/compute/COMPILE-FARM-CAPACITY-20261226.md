# Full-proof host screen: Compile Farm (26 December 2026)

**Decision: candidate for a no-cost allocation, not an authorized or booked runner.** The [Compile Farm](https://portal.cfarm.net/) serves free-software development. Its [published fleet](https://portal.cfarm.net/machines/list/) lists two native x86-64 Linux machines with enough **installed** capacity for the current planning envelope:

| Host | Published operating system | Published RAM | Published disk |
|---|---|---:|---:|
| cfarm137 | Debian 13.8 (trixie) | 125.5 GB | 2.0 TB |
| cfarm136 | Debian (forky) | 125.5 GB | 2.5 TB |

Prefer cfarm137 for evaluation because it lists a stable Debian release. This is a shared service, not a dedicated VM. The listed disk is total filesystem capacity, not a user quota or free scratch figure. Published uptime does not guarantee a long job. Provider [hosting terms](https://portal.cfarm.net/rules/hosts) describe availability as best effort. No bandwidth, exclusive allocation, interruption-free runtime or performance was measured. The old 280-minute exit 124 is a timeout, not a known total duration or proof of memory exhaustion.

## Eligibility, use and next decision

- The pinned fork contains the [Apache 2.0 license](https://github.com/SmitVadodariya/rattle/blob/14c3d8b44d002f8d6bde3608bc0d15a66f02e372/LICENSE). Eligibility to apply is distinct from permission to run. The [application](https://portal.cfarm.net/users/new/) requires a human-reviewed description of free-software contributions, links to the work and its license, and intended use. The farm is not a general-purpose compute entitlement.
- Do not schedule a proof on the strength of the machine list. First obtain an approved project-related account and confirmation that the proposed multi-hour, high-memory workload and scratch use fit the shared service. Do not treat farms as public CI runners or distribute work across machines without approval.
- Once permission exists, measure effective per-process/cgroup memory and available memory, available *writable* disk and actual quota on the intended filesystem, allowed runtime and local backup/retention rules. The planning envelope is 48 GiB RAM and 180 GB disk, not a measured minimum. Collect these measurements before staging a large dataset.
- Independently obtain the exact reference listing, verified-program MIR and main identity, ordered proof inputs and matching original checker tools/action closure. A host does not provide missing artifacts. See the pinned [acceptance gates](https://github.com/SmitVadodariya/rattle/blob/14c3d8b44d002f8d6bde3608bc0d15a66f02e372/universal/CRITICAL-PATH-20261226.md).
- **Evidence boundary:** public capacity and the application path were verified. No application, account access, machine reservation, copy of inputs or proof job was performed. No change to the released code, production settings or formal result.

## Optional application text (draft, not submitted)

> I maintain the [Rattle research fork](https://github.com/SmitVadodariya/rattle). Our work includes [Windows/Linux compiler validation and reproducibility records](https://github.com/SmitVadodariya/rattle/tree/2504478f6c9b6da1d02e466d79fd4ed831a55266/universal/validation/win64-selection-20261225), under the repository's Apache 2.0 license. I would like to test reproducibility of the original compiler checker on x86-64 Linux once its matching build inputs are complete. Before running, could you confirm whether a multi-hour run planning for 48 GiB RAM and 180 GB of temporary disk fits the fair-use limits on a shared machine, and recommend a machine and window? I am not asking for a dedicated server or permanent storage.
