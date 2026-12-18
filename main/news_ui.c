// main/news_ui.c -- poster-style news screens on the 240x320 panel.
//
// Text limits (lines x width) must stay in sync with LIMITS in tools/news/news_pack.py,
// which rejects content that would not fit here.
#include "news_ui.h"

#include <stdio.h>

#include "lvgl.h"

LV_FONT_DECLARE(news_font_16);
LV_FONT_DECLARE(news_font_24b);

#define C_BG      0x0E1116
#define C_PANEL   0x1A1E26
#define C_TEXT    0xF2F4F7
#define C_MUTED   0x8B93A1
#define C_GOOD    0xF2555A   // A-share convention: red = favourable
#define C_RISK    0x2DBE7E   // green = under pressure
#define C_NEUTRAL 0xF5A524

#define MARGIN   16
#define TEXT_W   208
#define HEADER_H 50

static const char *const PAGE_NAMES[3] = { "产业链", "商业应用", "中长期" };

static lv_image_dsc_t s_img[NEWS_PACK_MAX_ITEMS];
static lv_obj_t *s_screen;
static lv_obj_t *s_battery;
static int s_soc = -1;

static lv_obj_t *label(lv_obj_t *parent, const lv_font_t *font, uint32_t color,
                       int x, int y, int w, int lines, const char *text) {
    lv_obj_t *l = lv_label_create(parent);
    lv_obj_set_style_text_font(l, font, 0);
    lv_obj_set_style_text_color(l, lv_color_hex(color), 0);
    lv_obj_set_pos(l, x, y);
    if (w > 0) {
        lv_obj_set_width(l, w);
        // Fixed height = lines * line_height + gaps; DOTS is a last guard, the packer
        // already rejects text that needs more lines.
        lv_obj_set_style_text_line_space(l, 2, 0);
        lv_obj_set_height(l, lines * font->line_height + (lines - 1) * 2);
        lv_label_set_long_mode(l, LV_LABEL_LONG_MODE_DOTS);
    }
    lv_label_set_text(l, text);
    return l;
}

static lv_obj_t *box(lv_obj_t *parent, int x, int y, int w, int h, uint32_t color, int radius) {
    lv_obj_t *o = lv_obj_create(parent);
    lv_obj_remove_style_all(o);
    lv_obj_set_style_bg_opa(o, LV_OPA_COVER, 0);
    lv_obj_set_style_bg_color(o, lv_color_hex(color), 0);
    lv_obj_set_style_radius(o, radius, 0);
    lv_obj_set_pos(o, x, y);
    lv_obj_set_size(o, w, h);
    lv_obj_remove_flag(o, LV_OBJ_FLAG_SCROLLABLE);
    return o;
}

static void battery_refresh(void) {
    if (!s_battery) return;
    if (s_soc < 0) {
        lv_obj_add_flag(s_battery, LV_OBJ_FLAG_HIDDEN);
        return;
    }
    const char *sym = s_soc > 80 ? LV_SYMBOL_BATTERY_FULL : s_soc > 55 ? LV_SYMBOL_BATTERY_3
                    : s_soc > 30 ? LV_SYMBOL_BATTERY_2 : s_soc > 10 ? LV_SYMBOL_BATTERY_1
                    : LV_SYMBOL_BATTERY_EMPTY;
    lv_label_set_text_fmt(s_battery, "%s %d%%", sym, s_soc);
    lv_obj_remove_flag(s_battery, LV_OBJ_FLAG_HIDDEN);
}

static void battery_create(lv_obj_t *parent) {
    s_battery = lv_label_create(parent);
    lv_obj_set_style_text_font(s_battery, &lv_font_montserrat_14, 0);
    lv_obj_set_style_text_color(s_battery, lv_color_hex(C_TEXT), 0);
    lv_obj_set_style_bg_color(s_battery, lv_color_black(), 0);
    lv_obj_set_style_bg_opa(s_battery, LV_OPA_40, 0);
    lv_obj_set_style_radius(s_battery, 8, 0);
    lv_obj_set_style_pad_hor(s_battery, 6, 0);
    lv_obj_set_style_pad_ver(s_battery, 2, 0);
    lv_obj_align(s_battery, LV_ALIGN_TOP_RIGHT, -MARGIN, 12);
    battery_refresh();
}

static lv_obj_t *screen_reset(void) {
    if (!s_screen) {
        s_screen = lv_obj_create(NULL);
        lv_obj_remove_flag(s_screen, LV_OBJ_FLAG_SCROLLABLE);
        lv_obj_set_style_bg_color(s_screen, lv_color_hex(C_BG), 0);
        lv_obj_set_style_bg_opa(s_screen, LV_OPA_COVER, 0);
        lv_screen_load(s_screen);
    }
    lv_obj_clean(s_screen);
    s_battery = NULL;
    return s_screen;
}

static uint32_t stance_color(news_stance_t s) {
    return s == NEWS_STANCE_POSITIVE ? C_GOOD : s == NEWS_STANCE_NEGATIVE ? C_RISK : C_NEUTRAL;
}

static const char *stance_text(news_stance_t s) {
    return s == NEWS_STANCE_POSITIVE ? "▲ AI 判断 · 偏利好"
         : s == NEWS_STANCE_NEGATIVE ? "▼ AI 判断 · 偏承压" : "● AI 判断 · 中性";
}

static void show_poster(lv_obj_t *scr, const news_pack_t *pack, uint16_t index,
                        const news_item_t *it) {
    if (it->image) {
        lv_obj_t *img = lv_image_create(scr);
        lv_image_set_src(img, &s_img[index]);
        lv_obj_set_pos(img, 0, 0);
    } else {
        box(scr, 0, 0, 240, pack->img_h, it->accent, 0);
    }
    lv_obj_t *chip = label(scr, &news_font_16, C_TEXT, MARGIN, 12, 0, 1, it->field[NEWS_F_CATEGORY]);
    lv_obj_set_style_bg_color(chip, lv_color_hex(it->accent), 0);
    lv_obj_set_style_bg_opa(chip, LV_OPA_COVER, 0);
    lv_obj_set_style_radius(chip, 4, 0);
    lv_obj_set_style_pad_hor(chip, 6, 0);
    battery_create(scr);

    int y = pack->img_h + 10;
    label(scr, &news_font_24b, C_TEXT, MARGIN, y, TEXT_W, 3, it->field[NEWS_F_TITLE]);

    lv_obj_t *v = box(scr, 12, 218, 216, 70, C_PANEL, 8);
    lv_obj_set_style_border_side(v, LV_BORDER_SIDE_LEFT, 0);
    lv_obj_set_style_border_width(v, 4, 0);
    lv_obj_set_style_border_color(v, lv_color_hex(stance_color(it->stance)), 0);
    label(v, &news_font_16, stance_color(it->stance), 14, 4, 0, 1, stance_text(it->stance));
    label(v, &news_font_16, C_TEXT, 14, 25, 184, 2, it->field[NEWS_F_VERDICT]);

    char src[96];
    snprintf(src, sizeof(src), "%s · %s", it->field[NEWS_F_SOURCE], it->field[NEWS_F_DATE]);
    label(scr, &news_font_16, C_MUTED, MARGIN, 293, 160, 1, src);
    char idx[16];
    snprintf(idx, sizeof(idx), "%02u/%02u", (unsigned)index + 1, (unsigned)pack->count);
    lv_obj_t *n = label(scr, &lv_font_montserrat_14, C_MUTED, 0, 0, 0, 1, idx);
    lv_obj_align(n, LV_ALIGN_TOP_RIGHT, -MARGIN, 296);
}

static lv_obj_t *header(lv_obj_t *scr, const news_item_t *it, const char *title) {
    lv_obj_t *h = box(scr, 0, 0, 240, HEADER_H, it->accent, 0);
    label(h, &news_font_24b, C_TEXT, 18, 12, 0, 1, title);
    battery_create(scr);
    return h;
}

static void hint(lv_obj_t *scr, const char *left, const char *right) {
    if (left) label(scr, &news_font_16, C_MUTED, MARGIN, 294, 0, 1, left);
    lv_obj_t *r = label(scr, &news_font_16, C_MUTED, 0, 0, 0, 1, right);
    lv_obj_align(r, LV_ALIGN_TOP_RIGHT, -MARGIN, 294);
}

static void show_overview(lv_obj_t *scr, const news_item_t *it) {
    header(scr, it, "新闻概览");
    label(scr, &news_font_16, C_TEXT, MARGIN, 58, TEXT_W, 2, it->field[NEWS_F_TITLE]);
    box(scr, MARGIN, 106, 36, 3, it->accent, 1);
    label(scr, &news_font_16, 0xC9CED6, MARGIN, 116, TEXT_W, 8, it->field[NEWS_F_SUMMARY]);
    hint(scr, NULL, "OK 产业链 →");
}

static void industry_column(lv_obj_t *scr, int x, uint32_t color, const char *head,
                            const news_item_t *it, int page, bool good) {
    lv_obj_t *col = box(scr, x, 176, 106, 112, C_PANEL, 8);
    label(col, &news_font_16, color, 7, 5, 0, 1, head);
    for (int i = 0; i < NEWS_LIST_MAX; i++) {
        const char *name = good ? news_page_good(it, page, i) : news_page_risk(it, page, i);
        if (!name[0]) break;
        label(col, &news_font_16, C_TEXT, 7, 28 + i * 20, 92, 1, name);
    }
}

static void show_analysis(lv_obj_t *scr, const news_item_t *it, int page) {
    lv_obj_t *h = header(scr, it, PAGE_NAMES[page]);
    char step[16];
    snprintf(step, sizeof(step), "%d/3", page + 1);
    lv_obj_t *s = label(h, &lv_font_montserrat_14, C_TEXT, 0, 0, 0, 1, step);
    lv_obj_align_to(s, lv_obj_get_child(h, 0), LV_ALIGN_OUT_RIGHT_BOTTOM, 8, -3);

    label(scr, &news_font_16, C_MUTED, MARGIN, 56, TEXT_W, 1, it->field[NEWS_F_TITLE]);
    label(scr, &news_font_16, C_TEXT, MARGIN, 82, TEXT_W, 4, news_page_text(it, page));
    industry_column(scr, 12, C_GOOD, "▲ 利好", it, page, true);
    industry_column(scr, 122, C_RISK, "▼ 挑战", it, page, false);
    static const char *const NEXT[3] = { "OK 商业应用 →", "OK 中长期 →", "OK 回到封面" };
    hint(scr, "仅供参考", NEXT[page]);
}

void news_ui_init(const news_pack_t *pack) {
    for (uint16_t i = 0; i < pack->count; i++) {
        news_item_t it;
        if (!news_pack_item(pack, i, &it) || !it.image) continue;
        // One descriptor per picture: LVGL caches by descriptor address.
        s_img[i] = (lv_image_dsc_t){
            .header = { .magic = LV_IMAGE_HEADER_MAGIC, .cf = LV_COLOR_FORMAT_RGB565,
                        .w = pack->img_w, .h = pack->img_h, .stride = pack->img_w * 2 },
            .data_size = (uint32_t)pack->img_w * pack->img_h * 2,
            .data = it.image,
        };
    }
}

void news_ui_splash(const news_pack_t *pack, const char *source) {
    lv_obj_t *scr = screen_reset();
    box(scr, MARGIN, 96, 6, 92, C_GOOD, 2);
    label(scr, &news_font_24b, C_TEXT, 32, 92, 0, 1, "海报新闻");
    label(scr, &news_font_16, C_MUTED, 32, 128, 0, 1, source);
    char info[48];
    snprintf(info, sizeof(info), "%s · %u 条", pack->date, (unsigned)pack->count);
    label(scr, &news_font_16, C_MUTED, 32, 152, 0, 1, info);
    label(scr, &news_font_16, C_MUTED, MARGIN, 224, TEXT_W, 3,
          "UP / DOWN  切换新闻\nOK  逐页看 AI 解读\n长按 OK  回到封面");
    battery_create(scr);
}

void news_ui_show(const news_pack_t *pack, const news_nav_t *nav) {
    news_item_t it;
    if (!news_pack_item(pack, nav->index, &it)) return;
    lv_obj_t *scr = screen_reset();
    switch (nav->page) {
    case NEWS_PAGE_POSTER:   show_poster(scr, pack, nav->index, &it); break;
    case NEWS_PAGE_OVERVIEW: show_overview(scr, &it); break;
    default:                 show_analysis(scr, &it, nav->page - NEWS_PAGE_CHAIN); break;
    }
}

void news_ui_error(const char *message) {
    lv_obj_t *scr = screen_reset();
    label(scr, &news_font_16, C_TEXT, MARGIN, 140, TEXT_W, 3, message);
}

void news_ui_set_battery(int soc) {
    s_soc = soc;
    battery_refresh();
}
