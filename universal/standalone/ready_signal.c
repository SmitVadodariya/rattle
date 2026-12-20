/* Run inside the private PID namespace. Only signal the child created here. */
#define _POSIX_C_SOURCE 200809L
#include <signal.h>
#include <stdio.h>
#include <string.h>
#include <sys/wait.h>
#include <unistd.h>

int main(void) {
    int ends[2], status;
    if (pipe(ends)) return 110;
    pid_t child = fork();
    if (child < 0) return 111;
    if (!child) {
        close(ends[0]);
        if (dup2(ends[1], STDOUT_FILENO) < 0) _exit(112);
        close(ends[1]);
        execl("/src/example.link", "/src/example.link", "/tmp", (char *)NULL);
        _exit(113);
    }
    close(ends[1]);
    FILE *stream = fdopen(ends[0], "r");
    char line[64];
    if (!stream || !fgets(line,sizeof line,stream) || strcmp(line,"ready\n")) return 114;
    if (kill(child,SIGTERM)) return 115;
    fputs(line,stdout);
    int c;
    while ((c=fgetc(stream))!=EOF) putchar(c);
    if (ferror(stream) || fclose(stream)) return 116;
    if (waitpid(child,&status,0)!=child || !WIFEXITED(status)) return 117;
    return WEXITSTATUS(status);
}
