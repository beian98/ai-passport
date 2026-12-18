// main/main.c -- 海报新闻 (poster news cards) for FoloToy AI Passport.
//
// Shows the daily pack written to the `news` partition by tools/news/news_pack.py
// push; falls back to the 20 built-in items when that partition is empty or invalid.
// Controls are documented in news_nav.h.
#include "bsp_battery.h"
#include "bsp_button.h"
#include "bsp_display.h"
#include "bsp_i2c.h"
#include "esp_log.h"
#include "esp_partition.h"
#include "freertos/FreeRTOS.h"
#include "freertos/queue.h"
#include "freertos/task.h"
#include "news_nav.h"
#include "news_pack.h"
#include "news_ui.h"

static const char *TAG = "news";

#define NEWS_PARTITION_SUBTYPE ((esp_partition_subtype_t)0x40)
#define SPLASH_MS              1800
#define BATTERY_PERIOD_MS      30000

extern const uint8_t builtin_pack_start[] asm("_binary_builtin_news_pack_start");
extern const uint8_t builtin_pack_end[] asm("_binary_builtin_news_pack_end");

static news_pack_t s_pack;
static news_nav_t s_nav;
static QueueHandle_t s_keys;

// Returns a short description of the data source, or NULL when nothing is readable.
static const char *load_pack(void) {
    bool daily_bad = false;
    const esp_partition_t *part =
        esp_partition_find_first(ESP_PARTITION_TYPE_DATA, NEWS_PARTITION_SUBTYPE, "news");
    const void *map = NULL;
    esp_partition_mmap_handle_t handle;
    if (part && esp_partition_mmap(part, 0, part->size, ESP_PARTITION_MMAP_DATA, &map,
                                   &handle) == ESP_OK) {
        news_pack_err_t e = news_pack_open(&s_pack, map, part->size);
        if (e == NEWS_PACK_OK) return "每日更新";
        esp_partition_munmap(handle);
        // Wrong magic = leftovers from an earlier firmware, i.e. no pack was ever pushed.
        daily_bad = e != NEWS_PACK_EMPTY && e != NEWS_PACK_BAD_MAGIC;
        if (daily_bad) ESP_LOGW(TAG, "daily pack rejected (error %d), using built-in", e);
    } else {
        ESP_LOGW(TAG, "news partition missing or unmappable, using built-in");
    }
    news_pack_err_t e = news_pack_open(&s_pack, builtin_pack_start,
                                       (uint32_t)(builtin_pack_end - builtin_pack_start));
    if (e != NEWS_PACK_OK) {
        ESP_LOGE(TAG, "built-in pack invalid (error %d)", e);
        return NULL;
    }
    return daily_bad ? "内置新闻（更新包无效）" : "内置新闻";
}

// Button callbacks run on the shared esp_timer task: enqueue only.
static void on_key(bsp_btn_t btn, bsp_btn_ev_t ev, void *user) {
    (void)user;
    news_key_t key = btn == BSP_BTN_UP ? NEWS_KEY_UP : btn == BSP_BTN_DOWN ? NEWS_KEY_DOWN
                                                                           : NEWS_KEY_OK;
    if (ev == BSP_BTN_LONG && btn == BSP_BTN_OK) {
        key = NEWS_KEY_OK_LONG;
    } else if (ev != BSP_BTN_CLICK && ev != BSP_BTN_DOUBLE) {
        return;
    }
    (void)xQueueSend(s_keys, &key, 0);
    if (ev == BSP_BTN_DOUBLE) (void)xQueueSend(s_keys, &key, 0);  // fast browsing: two steps
}

static void input_task(void *arg) {
    (void)arg;
    bool splash = true;
    news_key_t key;
    for (;;) {
        bool got = xQueueReceive(s_keys, &key, splash ? pdMS_TO_TICKS(SPLASH_MS) : portMAX_DELAY);
        // Any key (or the timeout) only dismisses the splash.
        bool changed = splash || (got && news_nav_key(&s_nav, key));
        splash = false;
        if (changed && bsp_lvgl_lock(500)) {
            news_ui_show(&s_pack, &s_nav);
            bsp_lvgl_unlock();
        }
    }
}

void app_main(void) {
    bsp_i2c_init();
    if (bsp_display_init() != ESP_OK || !bsp_lvgl_init()) {
        ESP_LOGE(TAG, "display/LVGL init failed");
        return;
    }
    bsp_display_backlight(100);
    const bool battery_ok = bsp_battery_init() == ESP_OK;

    const char *source = load_pack();
    if (bsp_lvgl_lock(1000)) {
        news_ui_set_battery(battery_ok ? bsp_battery_soc() : -1);
        if (source) {
            news_ui_init(&s_pack);
            news_ui_splash(&s_pack, source);
        } else {
            news_ui_error("新闻数据损坏，请重新刷写固件");
        }
        bsp_lvgl_unlock();
    }
    if (!source) return;
    ESP_LOGI(TAG, "%s: %s, %u items", source, s_pack.date, (unsigned)s_pack.count);

    news_nav_init(&s_nav, s_pack.count);
    s_keys = xQueueCreate(8, sizeof(news_key_t));
    if (!s_keys || xTaskCreate(input_task, "news_input", 4096, NULL, 5, NULL) != pdPASS) {
        ESP_LOGE(TAG, "input task creation failed");
        return;
    }
    if (bsp_button_init(on_key, NULL) != ESP_OK) ESP_LOGE(TAG, "button init failed");

    while (battery_ok) {
        vTaskDelay(pdMS_TO_TICKS(BATTERY_PERIOD_MS));
        int soc = bsp_battery_soc();
        if (bsp_lvgl_lock(500)) {
            news_ui_set_battery(soc);
            bsp_lvgl_unlock();
        }
    }
}
