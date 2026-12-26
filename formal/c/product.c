/* Included by product_proof.py after the actual machine source, so both
   static production helpers can be called without exporting a test API. */
static uint64_t nondet64(void) { uint64_t x; __CPROVER_havoc_object(&x); return x; }

#define CHECK(p) __CPROVER_assert((p), #p)
#ifdef REACH
#define COVER(name, p) __CPROVER_assert(!(p), "reach " #name)
#else
#define COVER(name, p) ((void)0)
#endif

int main(void)
{
    uint64_t s = nondet64() & ACC;
    uint64_t r = nondet64() & (BIT(41) - 1);
    bool negative = nondet64() & 1, take = nondet64() & 1;
    uint64_t shifted = r;
    uint64_t next = product_step(s, &shifted, negative, take);
    uint64_t rounded = round_product(next);

    /* T42, T139. Transfer the shifted magnitude or its complement.
       Subtracting 2^43-1 on overflow implements the cyclic carry. */
    uint64_t term = negative ? ACC - r / 2 : r / 2;
    uint64_t total = s + (take ? term : 0);
    uint64_t expected = total > ACC ? total - ACC : total;

    /* T43, T140–141. The high extra position controls the correction
       in main units. The final six positions reproduce the original sign. */
    unsigned minus = expected >> 42;
    unsigned high = (expected >> 5) & 1;
    uint64_t main_word = expected / 64 + high - minus;
    uint64_t finish = 64 * main_word + (minus ? 63 : 0);
    __CPROVER_output("inputs", s, r, negative, take);
    __CPROVER_output("actual", shifted, next, rounded);
    __CPROVER_output("expected", r / 2, expected, finish);
    CHECK(shifted * 2 + r % 2 == r);
    CHECK(next == expected);
    CHECK(rounded == finish);
    CHECK(rounded <= ACC);
    CHECK((rounded >= next ? rounded - next : next - rounded) <= 32);
    COVER(omitted, !take && r % 2 && shifted);
    COVER(positive_carry, take && !negative && total > ACC);
    COVER(negative_transfer, take && negative && shifted && total < ACC);
    COVER(cancellation, take && negative && shifted && next == ACC);
    COVER(positive_tie, !minus && next % 64 == 32);
    COVER(negative_tie, minus && next % 64 == 31);
}
