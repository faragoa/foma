#include <stdio.h>
#include <stdlib.h>
#include "fomalib.h"

int main() {
    struct fsm *net;
    
    printf("Testing libfoma version: %s\n", fsm_get_library_version_string());
    
    // Test creating a simple FSM
    net = fsm_parse_regex("a b c", NULL, NULL);
    if (net == NULL) {
        printf("Error: Failed to create FSM\n");
        return 1;
    }
    
    printf("Successfully created FSM\n");
    
    // Test applying
    struct apply_handle *ah = apply_init(net);
    if (ah == NULL) {
        printf("Error: Failed to initialize apply handle\n");
        fsm_destroy(net);
        return 1;
    }
    
    char *result = apply_down(ah, "abc");
    if (result != NULL) {
        printf("Apply down result: %s\n", result);
    } else {
        printf("No result from apply down\n");
    }
    
    apply_clear(ah);
    fsm_destroy(net);
    
    printf("libfoma test completed successfully!\n");
    return 0;
}