// main/news_pack.h -- read-only parser for news packs (no ESP-IDF/LVGL, host-testable).
//
// Layout (little-endian), written by tools/news/news_pack.py:
//   header  32 B  "NWP1", u32 total_size, u32 crc32(bytes 12..total_size),
//                 u16 count, u16 img_w, u16 img_h, u16 0, char date[12]
//   entries count x 16 B  u32 text_off, u32 img_off (0 = none), u16 text_len,
//                         u8 stance, u8 0, u32 accent 0x00RRGGBB
//   text    NEWS_FIELD_COUNT NUL-terminated UTF-8 strings per item
//   images  img_w * img_h RGB565 little-endian, 4-byte aligned
#pragma once

#include <stdbool.h>
#include <stdint.h>

#define NEWS_PACK_HEADER_SIZE 32
#define NEWS_PACK_ENTRY_SIZE  16
#define NEWS_PACK_MAX_ITEMS   99
#define NEWS_LIST_MAX         4

enum {
    NEWS_F_CATEGORY,
    NEWS_F_TITLE,
    NEWS_F_VERDICT,
    NEWS_F_SUMMARY,
    NEWS_F_SOURCE,
    NEWS_F_DATE,
    NEWS_F_PAGES,                       // then 3 pages x (text, good[4], risk[4])
};
#define NEWS_PAGE_FIELDS  (1 + 2 * NEWS_LIST_MAX)
#define NEWS_FIELD_COUNT  (NEWS_F_PAGES + 3 * NEWS_PAGE_FIELDS)

typedef enum { NEWS_STANCE_NEUTRAL, NEWS_STANCE_POSITIVE, NEWS_STANCE_NEGATIVE } news_stance_t;

typedef enum {
    NEWS_PACK_OK,
    NEWS_PACK_EMPTY,        // erased flash (all 0xFF) or nothing written yet
    NEWS_PACK_BAD_MAGIC,
    NEWS_PACK_BAD_SIZE,
    NEWS_PACK_BAD_CRC,
    NEWS_PACK_BAD_ENTRY,
} news_pack_err_t;

typedef struct {
    const uint8_t *base;
    uint32_t size;
    uint16_t count;
    uint16_t img_w;
    uint16_t img_h;
    char date[12];
} news_pack_t;

typedef struct {
    const char *field[NEWS_FIELD_COUNT];
    const uint8_t *image;               // NULL when the item has no picture
    uint32_t accent;                    // 0x00RRGGBB
    news_stance_t stance;
} news_item_t;

uint32_t news_crc32(const uint8_t *data, uint32_t len);

// Validates the whole pack (CRC and every entry) so news_pack_item cannot fail later.
news_pack_err_t news_pack_open(news_pack_t *pack, const uint8_t *data, uint32_t avail);

bool news_pack_item(const news_pack_t *pack, uint16_t index, news_item_t *out);

// Page p (0..2) field helpers.
static inline const char *news_page_text(const news_item_t *it, int p) {
    return it->field[NEWS_F_PAGES + p * NEWS_PAGE_FIELDS];
}
static inline const char *news_page_good(const news_item_t *it, int p, int i) {
    return it->field[NEWS_F_PAGES + p * NEWS_PAGE_FIELDS + 1 + i];
}
static inline const char *news_page_risk(const news_item_t *it, int p, int i) {
    return it->field[NEWS_F_PAGES + p * NEWS_PAGE_FIELDS + 1 + NEWS_LIST_MAX + i];
}
