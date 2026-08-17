// stream.c - streaming sequential array access
#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>

int main(int argc, char **argv) {
    int N = argc>1 ? atoi(argv[1]) : 2000000; // array size
    int repeat = argc>2 ? atoi(argv[2]) : 5;

    double *A = malloc((size_t)N * sizeof(double));
    if (!A) { perror("malloc"); return 1; }

    for (int i=0;i<N;++i) A[i] = i * 1.0;

    volatile double s = 0.0;
    for (int r=0;r<repeat;++r) {
        for (int i=0;i<N;++i) s += A[i];
    }

    printf("sum %g\n", s);
    free(A);
    return 0;
}
