/* 只提供扫描逻辑。外部主控须自行实现三态引脚回调，序号为 1 至 4。
   每 1 ms 调用一次。先释放上一对输出，留出消隐时间后再使能新一对。
   3.3 V GPIO，所有输入无上下拉，高阻为 -1，低为 0，高为 1。
   由同一定时中断连续调用，不可重入。暂停或到点可冻结 elapsed_ms，扫描继续。
   停止刷新前先调用 wb_blank。翻转时，调用方复位 elapsed_ms 并改变 reverse。 */
#include <stdint.h>
typedef void (*wb_pin)(uint8_t line, int state);
static const uint8_t lines[12][2]={{1,2},{1,3},{1,4},{2,1},{2,3},{2,4},{3,1},{3,2},{3,4},{4,1},{4,2},{4,3}};
void wb_blank(wb_pin set) {
    for (uint8_t i=1;i<=4;i++) set(i,-1);
}
void wb_sand(uint32_t elapsed_ms, uint8_t reverse, wb_pin set, void (*blank_delay)(void)) {
    static const uint8_t release_order[6]={5,3,4,1,0,2};
    static const uint8_t fill_order[6]={10,9,11,7,8,6};
    uint32_t n=elapsed_ms>=60000u ? 6u : elapsed_ms*6u/60000u;
    static uint8_t next_slot=0;
    uint8_t slot=next_slot;
    next_slot=(uint8_t)((slot+1u)%6u);
    uint8_t lamp=slot<n ? fill_order[slot] : release_order[slot];
    if (reverse) lamp=11-lamp;
    wb_blank(set);
    blank_delay();
    set(lines[lamp][1],0);
    set(lines[lamp][0],1);
}
