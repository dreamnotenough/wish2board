#include <assert.h>
#include "alarm.h"

int main(void) {
    int sequence[] = {250,300,301,320,290,271,270,260,301};
    int expected[] = {0,0,1,1,1,1,0,0,1};
    Climate c = {0};
    for (int i=0; i<9; i++) {
        c = climate_next(c.alarm,1,sequence[i],652);
        assert(!c.fault && c.alarm==expected[i] && c.rh==652);
    }
    c = climate_next(c.alarm,0,310,550);
    assert(!c.alarm && c.fault && !c.temp && !c.rh);
    assert(!climate_next(c.alarm,1,290,610).alarm);
    assert(climate_next(0,1,290,1001).fault);
    assert(climate_next(0,1,-401,900).fault);
    assert(climate_next(0,1,1251,900).fault);
    return 0;
}
