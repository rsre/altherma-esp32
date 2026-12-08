#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <algorithm>
#include "catalog.h"
#include "layoutfix.h"
#include "control.h"
static void str(const char *s) {
  putchar('"');
  for (; *s; s++) {
    if (*s == '"' || *s == '\\') putchar('\\');
    putchar(*s);
  }
  putchar('"');
}
int main() {
  const int model = catalogFindModel("Altherma(EPGA D EAB-EAV-EAVZ D(J) series 11-16kW)");
  LayoutChecker lc;
  layoutCheckInit(lc, model);
  printf("{\"model\":%d,\"fields\":[", model);
  bool first = true;
  for (int i = 0; i < CATALOG_ENTRY_COUNT; i++) {
    const auto &e=CATALOG_ENTRIES[i];
    bool primary=catalogInModel(e,model), candidate=primary;
    for (unsigned r=0;r<lc.count;r++)
      for (unsigned c=1;c<lc.regs[r].count;c++)
        candidate |= e.reg==lc.regs[r].reg && catalogInModel(e,lc.regs[r].c[c].model);
    if (!candidate || e.size==0 || e.conv>=800 || layoutUnused(catalogLabel(e)) || strstr(catalogLabel(e),"[Future]") || strcmp(catalogLabel(e),"None")==0) continue;
    if (!first) putchar(','); first=false;
    printf("{\"reg\":%u,\"offset\":%u,\"converter\":%u,\"size\":%u,\"type\":%d,\"recommended\":%s,\"primary\":%s,\"label\":",e.reg,e.offset,e.conv,e.size,e.type,(e.flags&1)?"true":"false",primary?"true":"false"); str(catalogLabel(e)); putchar('}');
  }
  printf("],\"meters\":[");
  for (size_t i=0;i<CONTROL_PROFILE_COUNT;i++) {
    const auto &p=CONTROL_PROFILES[i];
    if(i) putchar(',');
    printf("{\"software\":");str(p.softwareId);
    printf(",\"heat_address\":%u,\"water_bar_address\":%u,\"counters\":[",p.ramHeatKwh,p.ramWaterBar);
    for(size_t c=0;c<UNIT_COUNTER_COUNT;c++){ if(c)putchar(','); printf("%u",unitCounterAddress(p.counters,c)); }
    printf("]}");
  }
  printf("]}\n");
}
