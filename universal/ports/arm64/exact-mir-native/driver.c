/* Only an AAPCS64 caller and byte recorder; no expected values or Rattle logic. */
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>

extern uint8_t rattle_18060(bool flag, uint8_t yes, uint8_t no);
extern uint8_t rattle_18061(void);
extern uint8_t rattle_18064(uint8_t input);
extern uint8_t rattle_18065(void);

int main(void) {
    if (fputc(rattle_18061(), stdout) == EOF || fputc(rattle_18065(), stdout) == EOF)
        return 2;
    for (unsigned flag = 0; flag < 2; ++flag)
        for (unsigned yes = 0; yes < 256; ++yes)
            for (unsigned no = 0; no < 256; ++no)
                if (fputc(rattle_18060((bool)flag, (uint8_t)yes, (uint8_t)no), stdout) == EOF)
                    return 2;
    for (unsigned input = 0; input < 256; ++input)
        if (fputc(rattle_18064((uint8_t)input), stdout) == EOF)
            return 2;
    return fflush(stdout) == EOF ? 2 : 0;
}
