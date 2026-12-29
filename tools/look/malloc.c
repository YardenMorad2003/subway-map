// Which library takes memory from the system's own store (malloc) inside the page's process: on Linux that is the drawing library, not the page. Large pieces by the place that asked, small ones by sampling.
//   gcc -O1 -shared -fPIC -o /tmp/malloc.so tools/look/malloc.c && mkdir -p /tmp/mh && LD_PRELOAD=/tmp/malloc.so SIGNAL=1 node tools/look/webkit.mjs site '[x, y, h, D, az, polar]'
// While it runs, /tmp/mh/live.PID holds how many bytes the drawing library has just now; webkit.mjs takes them off and prints the page alone, also at its fullest moment.
// webkit.mjs then signals the page's process after each place, which writes /tmp/mh/out.PID: live and highest kilobytes for each place in the code, with the libraries on the way there.
#define _GNU_SOURCE
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <execinfo.h>
#include <pthread.h>
#include <unistd.h>
#include <dlfcn.h>
#include <malloc.h>
#include <signal.h>
extern void *__libc_malloc(size_t); extern void __libc_free(void*); extern void *__libc_realloc(void*, size_t); extern void *__libc_calloc(size_t, size_t); extern void *__libc_memalign(size_t, size_t);
#define NS 4096
#define DEPTH 14
#define MIN 32768
typedef struct { void *st[DEPTH]; int n, gl; long live, peak, count; unsigned long h; } site_t;
static site_t sites[NS]; static pthread_mutex_t mu = PTHREAD_MUTEX_INITIALIZER; static __thread int in; static long small_live, big_live; static long own[2], *shown = own;   // shown[0]: bytes the drawing library holds, shown[1]: all of malloc's
#include <sys/mman.h>
#include <fcntl.h>
/* Is one of these places inside the drawing library (Mesa and its LLVM)? */
static int drawing(void **st, int n) { for (int i = 0; i < n; i++) { Dl_info d; if (dladdr(st[i], &d) && d.dli_fname && (strstr(d.dli_fname, "gallium") || strstr(d.dli_fname, "LLVM") || strstr(d.dli_fname, "libGL") || strstr(d.dli_fname, "libEGL") || strstr(d.dli_fname, "/dri/") || strstr(d.dli_fname, "mesa"))) return 1; } return 0; }
#define NP 1048576
static struct { void *p; int s; long n; } ptrs[NP];
static __thread long acc; static __thread int sampled;
static void note(void *p, size_t n) {
  if (!p) return; if (n < MIN) { __sync_fetch_and_add(&small_live, malloc_usable_size(p)); acc += n; if (acc < 65536) return; acc -= 65536; n = 65536; sampled = 1; }
  if (in) return; in = 1; void *st[DEPTH + 2]; int k = backtrace(st, DEPTH + 2); unsigned long h = 1469598103934665603UL; for (int i = 2; i < k; i++) h = (h ^ (unsigned long)st[i]) * 1099511628211UL;
  pthread_mutex_lock(&mu); unsigned i = h % NS; int known = 0, gl = 0; for (int t = 0; t < NS; t++, i = (i + 1) % NS) { if (!sites[i].h) break; if (sites[i].h == h) { known = 1; break; } }
  if (!known) { pthread_mutex_unlock(&mu); gl = drawing(st + 2, k - 2); pthread_mutex_lock(&mu); }   // asking whose a place is can wait for the loader, which may itself be waiting for memory: never with our lock held
  i = h % NS; for (int t = 0; t < NS; t++, i = (i + 1) % NS) { if (!sites[i].h) { sites[i].h = h; sites[i].n = k - 2; memcpy(sites[i].st, st + 2, sizeof(void*) * (k - 2)); sites[i].gl = gl; break; } if (sites[i].h == h) break; }
  sites[i].live += n; sites[i].count++; if (sites[i].live > sites[i].peak) sites[i].peak = sites[i].live; if (!sampled) big_live += n; if (sites[i].gl) shown[0] += n; shown[1] = small_live + big_live;
  unsigned j = ((unsigned long)p >> 4) % NP; for (int t = 0; t < NP; t++, j = (j + 1) % NP) if (!ptrs[j].p || ptrs[j].p == (void*)1) { ptrs[j].p = p; ptrs[j].s = i; ptrs[j].n = sampled ? -(long)n : n; break; }
  sampled = 0;
  pthread_mutex_unlock(&mu); in = 0;
}
static void gone(void *p) {
  if (!p) return; size_t u = malloc_usable_size(p); if (u < MIN) { __sync_fetch_and_sub(&small_live, u); unsigned j = ((unsigned long)p >> 4) % NP; int hit = 0; for (int t = 0; t < NP; t++, j = (j + 1) % NP) { void *q = ptrs[j].p; if (!q) break; if (q == p) { hit = 1; break; } } if (!hit) return; }
  pthread_mutex_lock(&mu); unsigned j = ((unsigned long)p >> 4) % NP; for (int t = 0; t < NP; t++, j = (j + 1) % NP) { if (!ptrs[j].p) break; if (ptrs[j].p == p) { long n = ptrs[j].n; if (sites[ptrs[j].s].gl) shown[0] -= n < 0 ? -n : n; if (n < 0) sites[ptrs[j].s].live += n; else { sites[ptrs[j].s].live -= n; big_live -= n; } shown[1] = small_live + big_live; ptrs[j].p = (void*)1; break; } }
  pthread_mutex_unlock(&mu);
}
void *malloc(size_t n) { void *p = __libc_malloc(n); note(p, n); return p; }
void *calloc(size_t a, size_t b) { void *p = __libc_calloc(a, b); note(p, a * b); return p; }
void free(void *p) { gone(p); __libc_free(p); }
void *realloc(void *p, size_t n) { gone(p); void *q = __libc_realloc(p, n); note(q, n); return q; }
void *memalign(size_t a, size_t n) { void *p = __libc_memalign(a, n); note(p, n); return p; }
int posix_memalign(void **r, size_t a, size_t n) { void *p = __libc_memalign(a, n); if (!p) return 12; note(p, n); *r = p; return 0; }
void *aligned_alloc(size_t a, size_t n) { void *p = __libc_memalign(a, n); note(p, n); return p; }
static void dump(int sig) {
  char name[64]; snprintf(name, 64, "/tmp/mh/out.%d", getpid()); FILE *f = fopen(name, "w"); if (!f) return; in = 1;
  fprintf(f, "small %ld MB, big %ld MB\n", small_live >> 20, big_live >> 20);
  for (int i = 0; i < NS; i++) if (sites[i].h && (sites[i].live > 1 << 20 || sites[i].peak > 8 << 20)) { fprintf(f, "SITE%s live %ld peak %ld count %ld\n", sites[i].gl ? " (drawing library)" : "", sites[i].live >> 10, sites[i].peak >> 10, sites[i].count); char **s = backtrace_symbols(sites[i].st, sites[i].n); for (int k = 0; k < sites[i].n; k++) fprintf(f, "  %s\n", s[k]); }
  fclose(f); in = 0;
}
__attribute__((constructor)) static void init(void) { signal(SIGUSR2, dump); char name[64]; snprintf(name, 64, "/tmp/mh/live.%d", getpid()); int f = open(name, O_RDWR | O_CREAT | O_TRUNC, 0644); if (f < 0 || ftruncate(f, 16)) return; void *m = mmap(0, 16, PROT_READ | PROT_WRITE, MAP_SHARED, f, 0); if (m != MAP_FAILED) shown = m; }   // webkit.mjs reads the two numbers ten times a second
