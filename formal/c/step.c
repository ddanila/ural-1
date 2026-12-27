#include "ural1.h"
#include "ref.h"

static unsigned nondet(void) { unsigned x; __CPROVER_havoc_object(&x); return x; }
static uint64_t nondet64(void) { uint64_t x; __CPROVER_havoc_object(&x); return x; }

#define CHECK(p) __CPROVER_assert((p), #p)
#ifdef REACH
#define COVER(name, p) __CPROVER_assert(!(p), "reach " #name)
#else
#define COVER(name, p) ((void)0)
#endif

int main(void)
{
    // CBMC leaves the automatic drum array symbolic. Only cells used by
    // this step need a width constraint, and aliased reads must agree.
    struct ural1 m;
    m.stop = URAL1_RUNNING;
    m.device = URAL1_IDLE;
    m.idle = URAL1_NO_IDLE;
    m.phase = m.print_mode = 0;
    m.hold_command = m.repeat = m.address_stop = false;
    m.punched.zones = m.magnetic.zones = 0;
    unsigned pc = nondet() & 03777, cmd = nondet() & 0777777;
    unsigned op = cmd >> 12 & 037, addr = cmd & 03777;
    bool idle = op == 0 || op == 027 || op == 033 || op == 035 || op == 036;
    __CPROVER_assume(idle || op == 1 || (op >= 021 && op <= 025) || op == 030 || op == 037);
    bool full = (cmd & 04000) && !(addr & 1);
    unsigned hi = m.drum[addr], lo = full ? m.drum[addr+1] : 0;
    __CPROVER_assume(hi <= 0777777 && lo <= 0777777);

    unsigned f = nondet() & 07777, keys = nondet() & 0177;
    unsigned active = nondet() & 1, omega = nondet() & 1;
    unsigned response = nondet();
    __CPROVER_assume(response <= 2);
    m.pc = pc;
    m.command = cmd;
    m.f = f;
    m.indexing = active;
    // B326: the counter clears at 3777, so no step starts there.
    __CPROVER_assume((f & 03777) != 03777);
    m.omega = omega;
    m.keys = keys;
    m.response = response;
    unsigned phi = nondet() & 1, lamp = nondet() & 1;
    m.phi = phi;
    m.phi_lamp = lamp;
    m.s = nondet64() & ((UINT64_C(1) << 37) - 1);
    m.extra = nondet() & 077;
    m.r = nondet64() & ((UINT64_C(1) << 36) - 1);
    uint64_t s = m.s, r = m.r;
    unsigned extra = m.extra;

    // Key numbers in the manual start at one.
    unsigned selector = addr & 7;
    unsigned key = (keys << 1) >> selector & 1;
    // Guess the specification's address so the read precedes execution.
    unsigned fetch_pc = nondet() & 03777;
    unsigned stored = m.drum[fetch_pc];
    __CPROVER_assume(stored <= 0777777);
    // The successor also passes through the register when it is skipped.
    unsigned next = (pc + 1) & 03777;
    __CPROVER_assume(m.drum[next] <= 0777777);
    struct ural1_event event = ural1_tact(&m);
    unsigned overflow = op == 1 && m.phi;
    bool skip = (op == 023 && key) || (overflow && response != 1);
    bool longer = skip || op == 030;
    CHECK(event.done == !longer);
    CHECK(event.idle == URAL1_NO_IDLE && !event.writes);
    CHECK(m.idle == (skip ? URAL1_IDLE_SKIP : URAL1_NO_IDLE));
    if (longer) {
        CHECK(m.pc == ((pc + (skip ? 2 : 1)) & 03777));
        CHECK(m.stop == URAL1_RUNNING);
        CHECK(skip || (m.phase == 1 && m.decoder == 030));
        // Restating the checked state as constants keeps the solver from
        // exploring every instruction again.
        m.stop = URAL1_RUNNING;
        if (skip) {
            m.idle = URAL1_IDLE_SKIP;
            event = ural1_tact(&m);
        } else {
            m.idle = URAL1_NO_IDLE;
            m.phase = 1;
            m.decoder = 030;
            event = ural1_tact(&m);
        }
        CHECK(event.idle == (skip ? URAL1_IDLE_SKIP : URAL1_NO_IDLE));
    }
    struct control_result ref = control_ref(pc, cmd, f, active, omega, key, hi,
                                            overflow, response, stored);
    CHECK(ref.next_pc <= 03777);
    __CPROVER_assume(fetch_pc == ref.next_pc);
    __CPROVER_output("inputs", pc, cmd, f, active, omega, keys, hi, lo, s, r, extra,
                     phi, lamp, overflow, response, stored);
    __CPROVER_output("actual", m.pc, m.f, m.indexing, m.command, m.stop);
    __CPROVER_output("expected", ref.next_pc, ref.next_f, ref.next_active, ref.effective, ref.stop);
    CHECK(event.done && !event.writes);
    CHECK(m.pc == ref.next_pc);
    CHECK(m.f == ref.next_f);
    CHECK(m.indexing == ref.next_active);
    CHECK(m.command == ref.effective);
    CHECK(m.stop == ref.stop);
    CHECK(m.phi == overflow);
    CHECK(m.phi_lamp == (lamp || overflow));
    if (op != 037 && op != 1) {
        CHECK(m.omega == omega);
        CHECK(m.s == s && m.extra == extra && m.r == r);
    }
    if (op == 037 && (!(cmd & 04000) || full)) {
        uint64_t word = ((uint64_t)hi << 18) | lo;
        bool negative = hi >> 17;
        uint64_t magnitude = word & ((UINT64_C(1) << 35) - 1);
        uint64_t acc = negative ? ((UINT64_C(1) << 37) - 1) - magnitude : magnitude;
        CHECK(m.s == acc && m.r == word && m.extra == (negative ? 077 : 0));
        CHECK(m.omega == negative);
    }
    COVER(wrap, idle && pc == 03777);
    COVER(taken, op == 021 && omega && addr != pc+1);
    COVER(fallthrough, op == 021 && !omega && addr != pc+1);
    COVER(jump, op == 022 && !omega && addr != pc+1);
    COVER(skip, op == 023 && key && pc == 03776);
    COVER(single, op == 024 && active && f == 07776);
    COVER(double, op == 024 && active && f == 03775);
    COVER(terminal, op == 024 && !active);
    COVER(begin_empty, op == 025 && addr == 0);
    COVER(begin_indexed, op == 025 && !active && addr && (stored & 0400000));
    COVER(carry, op == 030 && hi == 1 && stored == 0777777);
    COVER(alias, op == 030 && addr == ref.next_pc && hi > 0400000);
    COVER(halt_full, op == 037 && full && hi == 0400000 && lo == 0);
    COVER(halt_half, op == 037 && !(cmd & 04000) && (addr & 1));
    COVER(block, overflow && response == 1);
    COVER(overflow_skip, overflow && response == 0);
    COVER(overflow_stop, overflow && response == 2);
}
