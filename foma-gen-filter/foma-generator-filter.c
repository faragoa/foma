// foma-generator-filter.c
// Multi-threaded generator-filter using fomalib directly
// Usage: ./foma-generator-filter -f model.foma -n N -i generatoritems.txt -t threads -c chunk_size
// Only outputs successful results (like -s -q)

#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <pthread.h>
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
static char worklog_path[256] = "worklog.txt";

// Items
static char items[MAX_ITEMS][MAX_ITEM_LEN];
static int num_items = 0;
void idx_to_comb(uint64_t idx, int N, char *out);
// Thread pool
typedef struct {
    int thread_id;
    uint64_t start_idx;
    uint64_t end_idx;
    FILE *out;
    pthread_mutex_t *out_mutex;
    FILE *worklog;
    pthread_mutex_t *worklog_mutex;
} thread_job_t;
// Thread worker: only apply_up
void *worker(void *arg) {
    thread_job_t *job = (thread_job_t *)arg;
    struct fsm *net = fsm_read_binary_file(fst_path);
    if (!net) {
        fprintf(stderr, "Thread %d: Error: Failed to load FST from '%s'.\n", job->thread_id, fst_path);
        pthread_exit(NULL);
    }
    struct apply_handle *ah = apply_init(net);
    if (!ah) {
        fprintf(stderr, "Thread %d: Error: Failed to create apply handle.\n", job->thread_id);
        fsm_destroy(net);
        pthread_exit(NULL);
    }
    char input[N*MAX_ITEM_LEN*4+1];
    char last_item[N*MAX_ITEM_LEN*4+1];
    last_item[0] = '\0';
    for (uint64_t idx = job->start_idx; idx < job->end_idx; ++idx) {
        idx_to_comb(idx, N, input);
        char *result_up = apply_up(ah, input);
        if (result_up) {
            pthread_mutex_lock(job->out_mutex);
            fprintf(job->out, "%s -> %s (up)\n", input, result_up);
            pthread_mutex_unlock(job->out_mutex);
        }
        // Always update last_item
        strcpy(last_item, input);
    }
    // Log last item processed in this batch
    if (last_item[0] != '\0' && job->worklog && job->worklog_mutex) {
        pthread_mutex_lock(job->worklog_mutex);
        fprintf(job->worklog, "Thread %d batch [%" PRIu64 "-%" PRIu64 "]: last item: %s\n", job->thread_id, job->start_idx, job->end_idx-1, last_item);
        fflush(job->worklog);
        pthread_mutex_unlock(job->worklog_mutex);
    }
    apply_clear(ah);
    fsm_destroy(net);
    pthread_exit(NULL);
}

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
    while ((opt = getopt(argc, argv, "f:n:i:t:c:w:")) != -1) {
        switch (opt) {
            case 'f': strncpy(fst_path, optarg, sizeof(fst_path)-1); break;
            case 'n': N = atoi(optarg); break;
            case 'i': strncpy(items_path, optarg, sizeof(items_path)-1); break;
            case 't': num_threads = atoi(optarg); break;
            case 'c': chunk_size = atoi(optarg); break;
            case 'w': strncpy(worklog_path, optarg, sizeof(worklog_path)-1); break;
            default:
                fprintf(stderr, "Usage: %s -f model.foma -n N -i items.txt -t threads -c chunk_size -w worklog.txt\n", argv[0]);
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
    FILE *worklog = fopen(worklog_path, "a");
    if (!worklog) {
        fprintf(stderr, "Error: Could not open work log file '%s' for writing.\n", worklog_path);
        exit(1);
    }
    pthread_t threads[num_threads];
    thread_job_t jobs[num_threads];
    pthread_mutex_t out_mutex = PTHREAD_MUTEX_INITIALIZER;
    pthread_mutex_t worklog_mutex = PTHREAD_MUTEX_INITIALIZER;
    FILE *out = stdout;
    uint64_t idx = 0;
    double first_chunk_time = 0.0;
    int first_chunk_size = 0;
    int first_chunk = 1;
    while (idx < total) {
        int active = 0;
        struct timespec start, end;
        if (first_chunk) clock_gettime(CLOCK_MONOTONIC, &start);
        for (int t = 0; t < num_threads && idx < total; ++t) {
            jobs[t].thread_id = t;
            jobs[t].start_idx = idx;
            uint64_t next = idx + chunk_size;
            if (next > total) next = total;
            jobs[t].end_idx = next;
            jobs[t].out = out;
            jobs[t].out_mutex = &out_mutex;
            jobs[t].worklog = worklog;
            jobs[t].worklog_mutex = &worklog_mutex;
            pthread_create(&threads[t], NULL, worker, &jobs[t]);
            if (first_chunk) first_chunk_size += (next - idx);
            idx = next;
            active++;
        }
        for (int t = 0; t < active; ++t) pthread_join(threads[t], NULL);
        if (first_chunk) {
            clock_gettime(CLOCK_MONOTONIC, &end);
            first_chunk_time = (end.tv_sec - start.tv_sec) + (end.tv_nsec - start.tv_nsec) / 1e9;
            double est_total = (first_chunk_time / first_chunk_size) * total;
            fprintf(worklog, "Estimated total duration: %.2f seconds (based on first chunk of %d)\n", est_total, first_chunk_size);
            fflush(worklog);
            first_chunk = 0;
        }
    }
    fclose(worklog);
    return 0;
}
