#pragma once
#include <stdint.h>
void *memset(void *p,int ch,unsigned n){
    uint8_t *d=p;while(n--)*d++=ch;return p;
}
void *memcpy(void *d,const void *s,unsigned n){
    uint8_t *p=d;const uint8_t *q=s;while(n--)*p++=*q++;return d;
}
