// compute.c - ILP/compute bound benchmark
#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>

int main(int argc, char **argv) {
    long long iterations = argc>1 ? atoll(argv[1]) : 50000000LL;
    volatile double a=1.000001, b=1.000002, c=1.000003, d=1.000004;
    for (long long i = 0; i < iterations; ++i) {
        a = a * 1.0000001 + (double)(i & 255) * 1e-6;
        b = b * 1.0000002 + (double)((i+7) & 255) * 1e-6;
        c = c * 1.0000003 + (double)((i+13) & 255) * 1e-6;
        d = d * 1.0000004 + (double)((i+23) & 255) * 1e-6;
    }
    double out = a+b+c+d;
    printf("done %g\n", out);
    return (int)((long long)out & 255);
}
