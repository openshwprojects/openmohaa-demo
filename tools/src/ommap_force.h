/* Force-included into every ommap translation unit (see CMakeLists.txt). */
#pragma once

#include "cmdlib.h"
#include "mathlib.h"

/* skip the body of the engine's qfiles.h (and therefore q_shared.h) */
#define __QFILES_H__

#ifndef MAX_QPATH
#define MAX_QPATH 64
#endif

#include "mohbsp_qfiles.h"

/* ommap spells this one differently from the engine */
typedef dsideequation_t dsideEquation_t;
