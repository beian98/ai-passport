// main/news_ui.h -- news poster / overview / analysis screens.
// Every function must run in the LVGL task or with bsp_lvgl_lock() held.
#pragma once

#include "news_nav.h"
#include "news_pack.h"

// Prepares picture descriptors for the pack; call once before news_ui_show().
void news_ui_init(const news_pack_t *pack);

// Start-up cover: which data is shown ("source" is a short Chinese description).
void news_ui_splash(const news_pack_t *pack, const char *source);

void news_ui_show(const news_pack_t *pack, const news_nav_t *nav);

void news_ui_error(const char *message);

// State of charge 0..100, or -1 to hide the indicator.
void news_ui_set_battery(int soc);
