/* Host-only interoperability test. No socket, device, key or remote endpoint. */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#ifdef _WIN32
#include <fcntl.h>
#include <io.h>
#endif
#include "mbedtls/ssl.h"
#include "mbedtls/entropy.h"
#include "mbedtls/ctr_drbg.h"
#include "mbedtls/memory_buffer_alloc.h"
#include "mbedtls/error.h"
#include "mbedtls/version.h"

_Static_assert(MBEDTLS_SSL_IN_CONTENT_LEN == 4096, "wrong input limit");
_Static_assert(MBEDTLS_SSL_OUT_CONTENT_LEN == 4096, "wrong output limit");
static unsigned char pool[32768];

static int send_bytes(void *unused, const unsigned char *p, size_t n) {
    (void)unused;
    printf("W %zu\n",n);
    if (fwrite(p,1,n,stdout)!=n || fflush(stdout)) return -1;
    return (int)n;
}
static int recv_bytes(void *unused, unsigned char *p, size_t n) {
    (void)unused;
    char line[32];
    printf("R %zu\n",n);
    fflush(stdout);
    if (!fgets(line,sizeof(line),stdin)) return -1;
    size_t count = strtoul(line,NULL,10);
    if (!count || count>n || fread(p,1,count,stdin)!=count) return -1;
    return (int)count;
}
#define CHECK(call) do { int rc=(call); if(rc){ char err[160]; mbedtls_strerror(rc,err,sizeof(err)); \
    fprintf(stderr,"%s rc=%d %s flags=%lu\n",#call,rc,err,(unsigned long)mbedtls_ssl_get_verify_result(&ssl));return 2;} }while(0)

int main(int argc, char **argv) {
    if(argc!=3) return 1;
#ifdef _WIN32
    _setmode(_fileno(stdin),_O_BINARY);
    _setmode(_fileno(stdout),_O_BINARY);
#endif
    mbedtls_memory_buffer_alloc_init(pool,sizeof(pool));
    mbedtls_ssl_context ssl;
    mbedtls_ssl_config cfg;
    mbedtls_entropy_context entropy;
    mbedtls_ctr_drbg_context rng;
    mbedtls_x509_crt trust;
    mbedtls_ssl_init(&ssl);
    mbedtls_ssl_config_init(&cfg);
    mbedtls_entropy_init(&entropy);
    mbedtls_ctr_drbg_init(&rng);
    mbedtls_x509_crt_init(&trust);
    CHECK(mbedtls_ctr_drbg_seed(&rng,mbedtls_entropy_func,&entropy,NULL,0));
    CHECK(mbedtls_x509_crt_parse_file(&trust,argv[1]));
    CHECK(mbedtls_ssl_config_defaults(&cfg,MBEDTLS_SSL_IS_CLIENT,MBEDTLS_SSL_TRANSPORT_STREAM,MBEDTLS_SSL_PRESET_DEFAULT));
    mbedtls_ssl_conf_authmode(&cfg,MBEDTLS_SSL_VERIFY_REQUIRED);
    mbedtls_ssl_conf_ca_chain(&cfg,&trust,NULL);
    mbedtls_ssl_conf_rng(&cfg,mbedtls_ctr_drbg_random,&rng);
    mbedtls_ssl_conf_min_tls_version(&cfg,MBEDTLS_SSL_VERSION_TLS1_2);
    mbedtls_ssl_conf_max_tls_version(&cfg,MBEDTLS_SSL_VERSION_TLS1_2);
    CHECK(mbedtls_ssl_setup(&ssl,&cfg));
    CHECK(mbedtls_ssl_set_hostname(&ssl,argv[2]));
    mbedtls_ssl_set_bio(&ssl,NULL,send_bytes,recv_bytes,NULL);
    CHECK(mbedtls_ssl_handshake(&ssl));
    if(mbedtls_ssl_get_verify_result(&ssl)) return 3;
    const unsigned char req[]="POST /check HTTP/1.1\r\nHost: unit.test\r\nContent-Type: application/json\r\nContent-Length: 2\r\n\r\n{}";
    if(mbedtls_ssl_write(&ssl,req,sizeof(req)-1)!=sizeof(req)-1) return 4;
    const char expected[]="HTTP/1.1 200 OK\r\nContent-Length: 2\r\n\r\n{}";
    unsigned char buf[128];
    size_t off=0;
    while(off<sizeof(expected)-1) {
        int got=mbedtls_ssl_read(&ssl,buf+off,sizeof(buf)-off);
        if(got<=0) return 5;
        off+=(size_t)got;
    }
    if(off!=sizeof(expected)-1 || memcmp(buf,expected,off)) return 6;
    size_t used, blocks;
    mbedtls_memory_buffer_alloc_max_get(&used,&blocks);
    fprintf(stderr,"%s %s TLS peak=%zu blocks=%zu\n",MBEDTLS_VERSION_STRING,mbedtls_ssl_get_version(&ssl),used,blocks);
    mbedtls_ssl_free(&ssl);
    mbedtls_ssl_config_free(&cfg);
    mbedtls_x509_crt_free(&trust);
    mbedtls_ctr_drbg_free(&rng);
    mbedtls_entropy_free(&entropy);
    mbedtls_memory_buffer_alloc_free();
    return 0;
}
