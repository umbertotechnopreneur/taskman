# ramtaskman · understanding the numbers

We develop and test on Linux and Windows. The macOS backend is experimental: we do not test or validate it because we do not have a Mac available. Any macOS verification remains an external contribution; the project's CI does not include macOS.

The visual structure of gputaskman, adapted to memory on Linux, Windows and macOS.

| Field | Meaning |
|---|---|
| PSS | Private RAM plus a proportional share of shared pages |
| USS | Private_Clean + Private_Dirty: private resident pages |
| RSS | Resident pages, including shared pages; adding values may count them more than once |
| Swap | Swap from smaps_rollup, excluding shmem swap; shared pages may be counted more than once |
| SwapPSS | Proportional share of shared swap accounted for by smaps_rollup |
| RAM used | MemTotal − MemAvailable; this is not the sum of processes |
| Cache | Cached + Buffers + SReclaimable − Shmem; overlaps available memory |
| PSI some | Percentage of time with at least one task waiting for memory, averaged over 10 s |

**RAM bar:** fills the available width and partitions Linux OS counters into anonymous memory, file cache (Cached − Shmem), shared/tmpfs, buffers, reclaimable/non-reclaimable slab, other (a calculated residual), and free memory. These are accounting categories; their order does not represent physical addresses. Available memory is a separate indicator that includes reclaimable cache, so it is not another segment. Process clean/dirty and PSS details stay in **d**, because they overlap global counters. If fields are missing or the sample is inconsistent, the bar shows used/available memory and explains why the breakdown is absent. The legend also lists categories smaller than one character.

**App USS bar:** shows the top 10 apps with complete USS and the remaining complete apps. Its scale is the USS sum of complete apps in this sample, not total RAM. Numbers and colors refer to the legend. Partial groups are excluded and coverage is stated. Grouping follows the table; segments are not physical addresses.

**Windows/macOS:** USS and RSS come from psutil. Per-process PSS, Swap and SwapPSS are not exposed and remain n/a. Windows private commit/pagefile is NOT swap on disk. On macOS, RAM used is psutil total − available, not Activity Monitor's Memory Pressure.

**Application:** on Linux, an explicit systemd cgroup identifies an app instance, including helpers with different executables. Different users and instances remain separate. Without that identity, including on Windows/macOS, grouping uses user + executable, or user + name as a heuristic when the path cannot be read. The inspector shows the method.

**Search and filters.** Press **/** to search by name, executable or exact PID. Press **f** to filter by user or by memory state. **With swap** is available on Linux. **Partial data** checks for missing readings among supported counters. Filters combine. An app matches when one of its processes matches the search or memory state, and its total includes all members. Filters carry into the process view and apply before the Top 30 limit. Charts and dashboard counters cover the entire sample. **Enter** in search returns to the table. **Esc** in the search field restores the previous query and selection. **Reset** clears all filters. **Esc** in the process table returns to apps and keeps the filters.

**d** opens RAM details for the group or process: anonymous/file/shmem PSS, private and shared clean/dirty, anonymous pages, LazyFree and THP. These are Linux-only fields, n/a elsewhere. Rows are overlapping views and must not all be added together. Details fix the sample when opened; close and reopen to refresh. **Esc** or **d** closes details.

**Enter** on an app shows its processes. **Enter** or **r** on a process opens its memory regions. Each process has its own virtual address space. The bars in **d** show PSS and RSS separately.

In the map, **v** switches RSS/virtual addresses, **s** sorts, **/** searches files or an address 0x…, **f** filters type/state, **z** or **Enter** zooms to the selected region's neighborhood, **r** refreshes, and **Esc** clears filters/leaves zoom/goes back. The map follows virtual addresses, not physical frames. Gaps are excluded from the virtual scale and marked with │; regions smaller than one character remain in the table. Type describes the mapping's origin, not its contents: a file mapping can contain private CoW pages; only recognized heaps/stacks are labeled as such. Samples are on demand and show age, duration and read limits. Windows has experimental virtual ranges only; macOS has no region map.

In the map, press **b** to mark a complete sample as **Before**. Make the change you want to observe, then press **c** to capture **After** and compare. If you already took an After sample with **r**, **c** uses it. **Esc** returns to the map. In comparison, **v** switches available metrics, **s** changes sort order and **f** filters by state. **Ctrl+B** clears Before. **Ctrl+S** saves one sample or two distinct samples. **Ctrl+O** opens a file offline. Files contain metadata and may include personal paths. Missing readings and restructured regions show n/a where a delta is unavailable. An identical interval alone cannot establish that the allocation stayed the same or that memory leaked.

**n/a means the reading is unavailable.** An app total is n/a if even one value is missing. Coverage counts processes with a reading for the metric. Dashboard sums use all measured processes in the sample, including when the table is filtered. Reads are sequential and processes can change during sampling. Other users, sandboxes and procfs permissions may prevent reads. There is no automatic privilege elevation. HugeTLB is excluded from the ordinary RSS/PSS/USS counters shown here.

The program reads metadata, not /proc/PID/mem, cmdline, environment or app contents.

The compact view starts sorted by PSS on Linux and USS on Windows. The footer shows actions for the current view.

**g** apps/processes · **Enter** selected app's processes · **Esc** back to apps

**s** sort by a supported counter or name · **c** chart · **U** all/top 30 · **m** diagnostics/compact

In full diagnostics, press **l** to cycle through the system RAM bar, the app USS breakdown and numbers only.

**/** search · **f** filters · **d** details · **r** regions · **p** pause · **?** help · **q** quit
**A** About · **T** / **F2** Themes · **F1** Help · **Ctrl+K** Commands

**About** · **V** Copy version · **U** umbertogiacobbi.biz · **M** VibeWare · **G** GitHub

**Windows** · **L** Preview diagnostics → **S** Save ZIP → **E** Open email draft

Charts show the last 60 samples, percentages on a 0–100 scale. Blank space means missing data. The interval is a pause after sampling; actual elapsed time also includes the scan.
