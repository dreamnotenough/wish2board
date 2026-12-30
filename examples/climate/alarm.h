#pragma once

/* 单位为 0.1 ℃ 和 0.1 %RH。测量异常后丢弃旧状态，恢复时重新判定。 */
typedef struct {
    int temp, rh, alarm, fault;
} Climate;

static inline Climate climate_next(int last_alarm, int ok, int temp, int rh) {
    if (!ok || temp < -400 || temp > 1250 || rh < 0 || rh > 1000)
        return (Climate){0, 0, 0, 1};
    int alarm = temp > 300 || (temp > 270 && last_alarm);
    return (Climate){temp, rh, alarm, 0};
}
