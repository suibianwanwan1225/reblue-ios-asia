#pragma once

#include <cstdio>

#define CHECK(condition)                                                    \
  do {                                                                      \
    if (!(condition)) {                                                     \
      std::fprintf(stderr, "line %d: %s failed\n", __LINE__, #condition);   \
      return false;                                                         \
    }                                                                       \
  } while (false)
