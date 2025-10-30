// foma-generator-filter.c
// Multi-threaded generator-filter using fomalib directly
// Usage: ./foma-generator-filter -f model.foma -n N -i generatoritems.txt -t threads -c chunk_size
// Only outputs successful results (like -s -q)

#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <pthread.h> // will be removed
#include <unistd.h>
#include <errno.h>
#include <stdint.h>
#include "fomalib.h"

#define MAX_ITEMS 128
#define MAX_ITEM_LEN 16
#define MAX_LINE_LEN 1024

// Configurable parameters
static int N = 2;
static int num_threads = 4;
static int chunk_size = 10000;
static char fst_path[256] = "";
static char items_path[256] = "generatoritems.txt";

// Items
static char items[MAX_ITEMS][MAX_ITEM_LEN];
static int num_items = 0;

// No thread pool needed

// Utility: Read items from file
int read_items(const char *filename) {
    FILE *f = fopen(filename, "r");
    if (!f) {
        fprintf(stderr, "Error: Could not open items file '%s': %s\n", filename, strerror(errno));
        return -1;
    }
    char line[MAX_LINE_LEN];
    int count = 0;
    while (fgets(line, sizeof(line), f)) {
        char *p = strchr(line, '\n'); if (p) *p = 0;
        if (line[0]) {
            strncpy(items[count], line, MAX_ITEM_LEN-1);
            items[count][MAX_ITEM_LEN-1] = 0;
            count++;
            if (count >= MAX_ITEMS) {
                fprintf(stderr, "Warning: Maximum number of items (%d) reached, extra lines ignored.\n", MAX_ITEMS);
                break;
            }
        }
    }
    fclose(f);
    if (count == 0) {
        fprintf(stderr, "Error: No valid items found in '%s'.\n", filename);
        return -1;
    }
    return count;
}

// Utility: Generate the idx-th N-long combination as a string (variable-length, UTF-8 safe)
void idx_to_comb(uint64_t idx, int N, char *out) {
    char *p = out;
    int comb[MAX_ITEMS];
    for (int i = N-1; i >= 0; --i) {
        comb[i] = idx % num_items;
        idx /= num_items;
    }
    for (int i = 0; i < N; ++i) {
        strcpy(p, items[comb[i]]);
        p += strlen(items[comb[i]]);
    }
    *p = 0;
}



// Main
int main(int argc, char **argv) {
    int opt;
    while ((opt = getopt(argc, argv, "f:n:i:t:c:")) != -1) {
        switch (opt) {
            case 'f': strncpy(fst_path, optarg, sizeof(fst_path)-1); break;
            case 'n': N = atoi(optarg); break;
            case 'i': strncpy(items_path, optarg, sizeof(items_path)-1); break;
            case 't': num_threads = atoi(optarg); break;
            case 'c': chunk_size = atoi(optarg); break;
            default:
                fprintf(stderr, "Usage: %s -f model.foma -n N -i items.txt -t threads -c chunk_size\n", argv[0]);
                exit(1);
        }
    }
    if (!fst_path[0]) {
        fprintf(stderr, "Error: FST file (-f) is required.\n");
        exit(1);
    }
    if (N < 1) {
        fprintf(stderr, "Error: N (-n) must be >= 1.\n");
        exit(1);
    }
    if (num_threads < 1) {
        fprintf(stderr, "Error: Number of threads (-t) must be >= 1.\n");
        exit(1);
    }
    if (chunk_size < 1) {
        fprintf(stderr, "Error: Chunk size (-c) must be >= 1.\n");
        exit(1);
    }
    num_items = read_items(items_path);
    if (num_items < 1) {
        fprintf(stderr, "Error: No items loaded from '%s'.\n", items_path);
        exit(1);
    }
    uint64_t total = 1;
    for (int i = 0; i < N; ++i) total *= num_items;
    if (total == 0) {
        fprintf(stderr, "Error: No combinations to process (check N and items).\n");
        exit(1);
    }
    struct fsm *net = fsm_read_binary_file(fst_path);
    if (!net) {
        fprintf(stderr, "Error: Failed to load FST from '%s'.\n", fst_path);
        exit(1);
    }
    struct apply_handle *ah = apply_init(net);
    if (!ah) {
        fprintf(stderr, "Error: Failed to create apply handle.\n");
        fsm_destroy(net);
        exit(1);
    }
    char input[N*MAX_ITEM_LEN*4+1];
    int debug_count = 0, match_count = 0;
    for (uint64_t idx = 0; idx < total; ++idx) {
        idx_to_comb(idx, N, input);
        char *result = apply_down(ah, input);
        char *result_up = NULL;
        if (result) {
            fprintf(stdout, "%s -> %s\n", input, result);
            match_count++;
        } else {
            result_up = apply_up(ah, input);
            if (result_up) {
                fprintf(stdout, "%s -> %s (up)\n", input, result_up);
                match_count++;
            }
        }
    // Do not free result/result_up; fomalib manages the memory (see foma_filter.c)
    }
    apply_clear(ah);
    fsm_destroy(net);
    return 0;
}
