// chase.c - pointer-chasing random linked list
#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
#include <time.h>

typedef struct { int next; char pad[60]; } node_t; // 64 bytes

int main(int argc, char **argv) {
    int N = argc>1 ? atoi(argv[1]) : 200000;        // number of nodes
    long long steps = argc>2 ? atoll(argv[2]) : 5000000LL; // traversal steps

    node_t *A = malloc((size_t)N * sizeof(node_t));
    if (!A) { perror("malloc"); return 1; }

    // initialize permutation deterministically (Fisher-Yates with fixed seed)
    for (int i=0;i<N;i++) A[i].next = i;
    unsigned int seed = 12345;
    for (int i=N-1;i>0;--i) {
        seed = 1664525u * seed + 1013904223u;
        int j = seed % (i+1);
        int tmp = A[i].next; A[i].next = A[j].next; A[j].next = tmp;
    }

    int idx = 0;
    for (long long s=0; s<steps; ++s) {
        idx = A[idx].next;
    }

    printf("done %d\n", idx);
    free(A);
    return 0;
}
