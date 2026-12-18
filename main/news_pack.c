// main/news_pack.c -- see news_pack.h for the format.
#include "news_pack.h"

#include <string.h>

static uint32_t rd32(const uint8_t *p) {
    return (uint32_t)p[0] | (uint32_t)p[1] << 8 | (uint32_t)p[2] << 16 | (uint32_t)p[3] << 24;
}
static uint16_t rd16(const uint8_t *p) { return (uint16_t)(p[0] | p[1] << 8); }

uint32_t news_crc32(const uint8_t *data, uint32_t len) {
    // Nibble table: zlib-compatible CRC-32 without a 1 KB table.
    static const uint32_t T[16] = {
        0x00000000, 0x1DB71064, 0x3B6E20C8, 0x26D930AC, 0x76DC4190, 0x6B6B51F4,
        0x4DB26158, 0x5005713C, 0xEDB88320, 0xF00F9344, 0xD6D6A3E8, 0xCB61B38C,
        0x9B64C2B0, 0x86D3D2D4, 0xA00AE278, 0xBDBDF21C,
    };
    uint32_t c = 0xFFFFFFFFu;
    for (uint32_t i = 0; i < len; i++) {
        c ^= data[i];
        c = (c >> 4) ^ T[c & 15];
        c = (c >> 4) ^ T[c & 15];
    }
    return ~c;
}

news_pack_err_t news_pack_open(news_pack_t *pack, const uint8_t *data, uint32_t avail) {
    memset(pack, 0, sizeof(*pack));
    if (!data || avail < NEWS_PACK_HEADER_SIZE) return NEWS_PACK_BAD_SIZE;
    if (rd32(data) == 0xFFFFFFFFu) return NEWS_PACK_EMPTY;
    if (memcmp(data, "NWP1", 4) != 0) return NEWS_PACK_BAD_MAGIC;

    uint32_t size = rd32(data + 4);
    uint16_t count = rd16(data + 12), w = rd16(data + 14), h = rd16(data + 16);
    uint32_t text_start = NEWS_PACK_HEADER_SIZE + (uint32_t)count * NEWS_PACK_ENTRY_SIZE;
    if (size > avail || size < text_start || count == 0 || count > NEWS_PACK_MAX_ITEMS ||
        w == 0 || h == 0 || w > 320 || h > 320) {
        return NEWS_PACK_BAD_SIZE;
    }
    if (news_crc32(data + 12, size - 12) != rd32(data + 8)) return NEWS_PACK_BAD_CRC;

    const uint32_t img_bytes = (uint32_t)w * h * 2;
    for (uint16_t i = 0; i < count; i++) {
        const uint8_t *e = data + NEWS_PACK_HEADER_SIZE + i * NEWS_PACK_ENTRY_SIZE;
        uint32_t off = rd32(e), img = rd32(e + 4), len = rd16(e + 8);
        if (off < text_start || len == 0 || off > size || len > size - off ||
            data[off + len - 1] != 0) {
            return NEWS_PACK_BAD_ENTRY;
        }
        uint32_t nuls = 0;
        for (uint32_t k = 0; k < len; k++) nuls += data[off + k] == 0;
        if (nuls != NEWS_FIELD_COUNT || e[10] > NEWS_STANCE_NEGATIVE) return NEWS_PACK_BAD_ENTRY;
        if (img && (img % 4 || img < text_start || img > size || size - img < img_bytes)) {
            return NEWS_PACK_BAD_ENTRY;
        }
    }

    pack->base = data;
    pack->size = size;
    pack->count = count;
    pack->img_w = w;
    pack->img_h = h;
    memcpy(pack->date, data + 20, sizeof(pack->date) - 1);
    return NEWS_PACK_OK;
}

bool news_pack_item(const news_pack_t *pack, uint16_t index, news_item_t *out) {
    if (!pack->base || index >= pack->count) return false;
    const uint8_t *e = pack->base + NEWS_PACK_HEADER_SIZE + index * NEWS_PACK_ENTRY_SIZE;
    const char *s = (const char *)pack->base + rd32(e);
    for (int f = 0; f < NEWS_FIELD_COUNT; f++) {
        out->field[f] = s;
        s += strlen(s) + 1;
    }
    uint32_t img = rd32(e + 4);
    out->image = img ? pack->base + img : NULL;
    out->stance = (news_stance_t)e[10];
    out->accent = rd32(e + 12) & 0xFFFFFFu;
    return true;
}
