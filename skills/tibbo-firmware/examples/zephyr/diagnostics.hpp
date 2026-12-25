#pragma once
// Include after the application's LOG_MODULE_REGISTER, in one diagnostic .cpp.
// Enable stack info, stack initialization and Mbed TLS memory debugging in the build.
#include <zephyr/kernel.h>
#include <zephyr/logging/log.h>
#include <mbedtls/ssl.h>
#include <mbedtls/memory_buffer_alloc.h>
#if !defined(CONFIG_THREAD_STACK_INFO) || !defined(CONFIG_INIT_STACKS)
#error Enable CONFIG_THREAD_STACK_INFO and CONFIG_INIT_STACKS first
#endif
#if !defined(MBEDTLS_MEMORY_DEBUG) || !defined(MBEDTLS_MEMORY_BUFFER_ALLOC_C)
#error Rebuild the library with memory-buffer instrumentation
#endif
static_assert(MBEDTLS_SSL_IN_CONTENT_LEN == 4096, "Verify TLS input record length");
static_assert(MBEDTLS_SSL_OUT_CONTENT_LEN == 4096, "Verify TLS output record length");

static inline int report_usage(k_tid_t mid, k_tid_t low)
{
    size_t u_mid=0, u_low=0, peak=0, blocks=0;
    int err=k_thread_stack_space_get(mid, &u_mid);
    if (err) return err;
    err=k_thread_stack_space_get(low, &u_low);
    if (err) return err;
    mbedtls_memory_buffer_alloc_max_get(&peak, &blocks);
    LOG_INF("STACK unused mid=%u low=%u", (unsigned)u_mid, (unsigned)u_low);
    LOG_INF("TLS peak=%u blocks=%u", (unsigned)peak, (unsigned)blocks);
    return 0;
}
