/* SPDX-License-Identifier: Apache-2.0 */
#pragma once

#include "esp_err.h"

#ifdef __cplusplus
extern "C" {
#endif

esp_err_t bridge_environment_start(const char *timezone);

#ifdef __cplusplus
}
#endif
