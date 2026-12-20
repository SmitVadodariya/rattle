// SPDX-License-Identifier: Apache-2.0
// Test-only. Apply a *stricter* cap to this process. Never alter/detach an
// enclosing runner job. Failure to nest a job fails this test.
#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <stddef.h>
HANDLE cells_set_test_limit(SIZE_T limit) {
    HANDLE job = CreateJobObjectW(NULL, NULL);
    if (job == NULL) return NULL;
    JOBOBJECT_EXTENDED_LIMIT_INFORMATION info = {0}, got = {0};
    info.BasicLimitInformation.LimitFlags = JOB_OBJECT_LIMIT_PROCESS_MEMORY;
    info.ProcessMemoryLimit = limit;
    BOOL inside = FALSE;
    if (!SetInformationJobObject(job, JobObjectExtendedLimitInformation, &info, sizeof(info)) ||
        !AssignProcessToJobObject(job, GetCurrentProcess()) ||
        !IsProcessInJob(GetCurrentProcess(), job, &inside) || !inside ||
        !QueryInformationJobObject(job, JobObjectExtendedLimitInformation, &got, sizeof(got), NULL) ||
        !(got.BasicLimitInformation.LimitFlags & JOB_OBJECT_LIMIT_PROCESS_MEMORY) ||
        got.ProcessMemoryLimit != limit) {
        DWORD err = GetLastError();
        CloseHandle(job);
        SetLastError(err);
        return NULL;
    }
    return job;
}
BOOL cells_is_reserved_in(const void *base, const void *point) {
    MEMORY_BASIC_INFORMATION m;
    return VirtualQuery(point, &m, sizeof(m)) == sizeof(m) && m.AllocationBase == base && m.State == MEM_RESERVE;
}
void cells_close_test_job(HANDLE job) { CloseHandle(job); }
