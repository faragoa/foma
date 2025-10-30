/*
 * foma_filter - FST filtering and analysis tool for foma
 * 
 * Loads FST files and processes wordlists with filtering options
 */

#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include <sys/time.h>
#include "../foma/fomalib.h"

// Function to get current time in milliseconds
double get_time_ms() {
    struct timeval tv;
    gettimeofday(&tv, NULL);
    return tv.tv_sec * 1000.0 + tv.tv_usec / 1000.0;
}

// Function to trim whitespace from string
char *trim(char *str) {
    char *end;
    
    // Trim leading space
    while (*str == ' ' || *str == '\t' || *str == '\n' || *str == '\r') str++;
    
    if (*str == 0) return str;
    
    // Trim trailing space
    end = str + strlen(str) - 1;
    while (end > str && (*end == ' ' || *end == '\t' || *end == '\n' || *end == '\r')) end--;
    
    end[1] = '\0';
    return str;
}

int main(int argc, char *argv[]) {
    if (argc < 3 || argc > 5) {
        printf("Usage: %s <fst_file> <wordlist_file> [options]\n", argv[0]);
        printf("Example: %s network.foma words.txt\n", argv[0]);
        printf("Options:\n");
        printf("  -q, --quiet    Suppress header and footer output\n");
        printf("  -s, --success  Only show successful results (hide 'no result' entries)\n");
        return 1;
    }
    
    const char *fst_file = argv[1];
    const char *wordlist_file = argv[2];
    int quiet_mode = 0;
    int success_only = 0;
    
    // Check for option flags
    for (int i = 3; i < argc; i++) {
        if (strcmp(argv[i], "-q") == 0 || strcmp(argv[i], "--quiet") == 0) {
            quiet_mode = 1;
        } else if (strcmp(argv[i], "-s") == 0 || strcmp(argv[i], "--success") == 0) {
            success_only = 1;
        } else {
            printf("Error: Unknown option '%s'\n", argv[i]);
            printf("Usage: %s <fst_file> <wordlist_file> [options]\n", argv[0]);
            printf("Options:\n");
            printf("  -q, --quiet    Suppress header and footer output\n");
            printf("  -s, --success  Only show successful results (hide 'no result' entries)\n");
            return 1;
        }
    }
    
    if (!quiet_mode) {
        printf("=== Foma Performance Test ===\n");
        printf("Library version: %s\n", fsm_get_library_version_string());
        printf("FST file: %s\n", fst_file);
        printf("Wordlist file: %s\n", wordlist_file);
        printf("=============================\n\n");
    }
    
    // Load the FST
    if (!quiet_mode) {
        printf("Loading FST from %s...\n", fst_file);
    }
    double start_time = get_time_ms();
    
    struct fsm *net = fsm_read_binary_file(fst_file);
    if (net == NULL) {
        printf("Error: Could not load FST file '%s'\n", fst_file);
        printf("Make sure the file exists and is a valid foma binary file.\n");
        return 1;
    }
    
    double load_time = get_time_ms() - start_time;
    if (!quiet_mode) {
        printf("FST loaded successfully in %.2f ms\n", load_time);
    }
    
    // Initialize apply handle
    struct apply_handle *ah = apply_init(net);
    if (ah == NULL) {
        printf("Error: Failed to initialize apply handle\n");
        fsm_destroy(net);
        return 1;
    }
    
    if (!quiet_mode) {
        printf("Apply handle initialized\n\n");
    }
    
    // Open wordlist file
    FILE *wordlist = fopen(wordlist_file, "r");
    if (wordlist == NULL) {
        printf("Error: Could not open wordlist file '%s'\n", wordlist_file);
        apply_clear(ah);
        fsm_destroy(net);
        return 1;
    }
    
    // Process wordlist
    char line[1024];
    int word_count = 0;
    int success_count = 0;
    double total_apply_time = 0.0;
    
    if (!quiet_mode) {
        printf("Processing wordlist...\n");
        printf("%-20s -> %s\n", "Input", "Output");
        printf("----------------------------------------\n");
    }
    
    start_time = get_time_ms();
    
    while (fgets(line, sizeof(line), wordlist)) {
        char *word = trim(line);
        if (strlen(word) == 0) continue;
        
        word_count++;
        
        // Apply down (surface -> underlying)
        double apply_start = get_time_ms();
        char *result = apply_down(ah, word);
        double apply_end = get_time_ms();
        total_apply_time += (apply_end - apply_start);
        
        if (result != NULL) {
            success_count++;
            printf("%-20s -> %s\n", word, result);
        } else {
            if (!success_only) {
                printf("%-20s -> (no result)\n", word);
            }
        }
        
        // Also try apply up (underlying -> surface) if down failed
        if (result == NULL) {
            apply_start = get_time_ms();
            result = apply_up(ah, word);
            apply_end = get_time_ms();
            total_apply_time += (apply_end - apply_start);
            
            if (result != NULL) {
                success_count++;
                printf("%-20s -> %s (up)\n", word, result);
            }
        }
    }
    
    double total_time = get_time_ms() - start_time;
    
    fclose(wordlist);
    
    // Print statistics
    if (!quiet_mode) {
        printf("\n=== Performance Statistics ===\n");
        printf("Total words processed: %d\n", word_count);
        printf("Successful applications: %d (%.1f%%)\n", 
               success_count, word_count > 0 ? (100.0 * success_count / word_count) : 0.0);
        printf("Total processing time: %.2f ms\n", total_time);
        printf("Average time per word: %.3f ms\n", 
               word_count > 0 ? (total_time / word_count) : 0.0);
        printf("Total apply time: %.2f ms\n", total_apply_time);
        printf("Average apply time: %.3f ms\n", 
               word_count > 0 ? (total_apply_time / word_count) : 0.0);
        printf("Processing rate: %.1f words/second\n", 
               total_time > 0 ? (1000.0 * word_count / total_time) : 0.0);
        
        printf("\nTest completed successfully!\n");
    }
    
    // Cleanup
    apply_clear(ah);
    fsm_destroy(net);
    
    return 0;
}