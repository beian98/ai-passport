// Host test for main/news_pack.c. argv[1]: the committed built-in pack, which is
// written by tools/news/news_pack.py, so this also cross-checks writer and reader.
#include "news_pack.h"

#include <assert.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static void put32(uint8_t *p, uint32_t v) {
    p[0] = (uint8_t)v; p[1] = (uint8_t)(v >> 8); p[2] = (uint8_t)(v >> 16); p[3] = (uint8_t)(v >> 24);
}
static void put16(uint8_t *p, uint16_t v) { p[0] = (uint8_t)v; p[1] = (uint8_t)(v >> 8); }

// One item, 2x2 picture, every field "f<N>".
static uint32_t make_pack(uint8_t *buf) {
    memset(buf, 0, 1024);
    memcpy(buf, "NWP1", 4);
    put16(buf + 12, 1);
    put16(buf + 14, 2);
    put16(buf + 16, 2);
    memcpy(buf + 20, "2026-12-16", 10);
    uint32_t text = NEWS_PACK_HEADER_SIZE + NEWS_PACK_ENTRY_SIZE, p = text;
    for (int f = 0; f < NEWS_FIELD_COUNT; f++) p += (uint32_t)sprintf((char *)buf + p, "f%d", f) + 1;
    uint32_t img = (p + 3) & ~3u;
    uint8_t *e = buf + NEWS_PACK_HEADER_SIZE;
    put32(e, text);
    put32(e + 4, img);
    put16(e + 8, (uint16_t)(p - text));
    e[10] = NEWS_STANCE_NEGATIVE;
    put32(e + 12, 0x123456);
    uint32_t size = img + 2 * 2 * 2;
    put32(buf + 4, size);
    put32(buf + 8, news_crc32(buf + 12, size - 12));
    return size;
}

static void reseal(uint8_t *buf, uint32_t size) { put32(buf + 8, news_crc32(buf + 12, size - 12)); }

static void test_crc(void) {
    assert(news_crc32((const uint8_t *)"123456789", 9) == 0xCBF43926u);  // standard check value
}

static void test_synthetic(void) {
    uint8_t buf[1024];
    news_pack_t pack;
    news_item_t it;
    uint32_t size = make_pack(buf);

    assert(news_pack_open(&pack, buf, size) == NEWS_PACK_OK);
    assert(pack.count == 1 && pack.img_w == 2 && strcmp(pack.date, "2026-12-16") == 0);
    assert(news_pack_item(&pack, 0, &it));
    assert(strcmp(it.field[NEWS_F_TITLE], "f1") == 0);
    assert(strcmp(news_page_risk(&it, 2, 3), "f32") == 0);
    assert(it.stance == NEWS_STANCE_NEGATIVE && it.accent == 0x123456 && it.image);
    assert(!news_pack_item(&pack, 1, &it));

    // Larger region than the pack (a partition) is fine; a truncated one is not.
    assert(news_pack_open(&pack, buf, sizeof(buf)) == NEWS_PACK_OK);
    assert(news_pack_open(&pack, buf, size - 1) == NEWS_PACK_BAD_SIZE);

    uint8_t erased[64];
    memset(erased, 0xFF, sizeof(erased));
    assert(news_pack_open(&pack, erased, sizeof(erased)) == NEWS_PACK_EMPTY);

    buf[0] = 'X';
    assert(news_pack_open(&pack, buf, size) == NEWS_PACK_BAD_MAGIC);
    make_pack(buf);
    buf[size - 1] ^= 1;  // flipped image bit
    assert(news_pack_open(&pack, buf, size) == NEWS_PACK_BAD_CRC);

    make_pack(buf);      // a missing NUL: one field fewer than required
    buf[NEWS_PACK_HEADER_SIZE + NEWS_PACK_ENTRY_SIZE + 2] = 'x';
    reseal(buf, size);
    assert(news_pack_open(&pack, buf, size) == NEWS_PACK_BAD_ENTRY);

    make_pack(buf);      // text offset near UINT32_MAX must not wrap around
    put32(buf + NEWS_PACK_HEADER_SIZE, 0xFFFFFFF0u);
    reseal(buf, size);
    assert(news_pack_open(&pack, buf, size) == NEWS_PACK_BAD_ENTRY);

    make_pack(buf);      // picture running past the end
    put32(buf + NEWS_PACK_HEADER_SIZE + 4, size - 4);
    reseal(buf, size);
    assert(news_pack_open(&pack, buf, size) == NEWS_PACK_BAD_ENTRY);

    make_pack(buf);      // unknown stance
    buf[NEWS_PACK_HEADER_SIZE + 10] = 7;
    reseal(buf, size);
    assert(news_pack_open(&pack, buf, size) == NEWS_PACK_BAD_ENTRY);
}

static void test_builtin(const char *path) {
    FILE *f = fopen(path, "rb");
    assert(f);
    fseek(f, 0, SEEK_END);
    long n = ftell(f);
    fseek(f, 0, SEEK_SET);
    uint8_t *data = malloc((size_t)n);
    assert(data && fread(data, 1, (size_t)n, f) == (size_t)n);
    fclose(f);

    news_pack_t pack;
    assert(news_pack_open(&pack, data, (uint32_t)n) == NEWS_PACK_OK);
    assert(pack.count == 20 && pack.img_w == 240 && pack.img_h == 112);
    for (uint16_t i = 0; i < pack.count; i++) {
        news_item_t it;
        assert(news_pack_item(&pack, i, &it));
        assert(it.image && it.field[NEWS_F_TITLE][0] && it.field[NEWS_F_SUMMARY][0]);
        for (int p = 0; p < 3; p++) {
            assert(news_page_text(&it, p)[0]);
            assert(news_page_good(&it, p, 0)[0] && news_page_risk(&it, p, 0)[0]);
        }
    }
    free(data);
}

int main(int argc, char **argv) {
    test_crc();
    test_synthetic();
    if (argc > 1) test_builtin(argv[1]);
    puts("test_news_pack: PASS");
    return 0;
}
